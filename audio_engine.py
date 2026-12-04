"""
Mesin Pemutar Suara Alarm Imsak, Tarhim/Syiir Pra-Adzan, & Adzan untuk Windows.
Mendukung file .MP3, .WAV, .M4A, .OGG, dan .WMA tanpa perlu pip install tambahan,
menggunakan rantai pemutar otomatis:
1) FFplay (jika tersedia di PATH sistem, tanpa jendela konsol)
2) Windows MCI (winmm.dll)
3) Windows 10/11 WinRT MediaPlayer (bawaan Windows tanpa instalasi)
4) winsound bawaan Python (cadangan akhir untuk .WAV)
"""

from __future__ import annotations

import ctypes
import pathlib
import shutil
import subprocess
import wave
import winsound

from app_paths import APP_DIR, RESOURCE_DIR

ALIAS = "alarm_adzan_player"
CREATE_NO_WINDOW = 0x08000000

_DURATION_CACHE: dict[tuple[str, float], float | None] = {}


def _find_tool(name: str) -> str | None:
    for folder in (APP_DIR, RESOURCE_DIR):
        cand = folder / f"{name}.exe"
        if cand.exists():
            return str(cand)
    return shutil.which(name)


def get_audio_duration(file_path: str | pathlib.Path) -> float | None:
    """Kembalikan durasi audio dalam detik (jika bisa dideteksi), dengan cache."""
    path = pathlib.Path(file_path).resolve()
    if not path.exists():
        return None
    try:
        cache_key = (str(path), path.stat().st_mtime)
    except OSError:
        return None
    if cache_key in _DURATION_CACHE:
        return _DURATION_CACHE[cache_key]

    dur: float | None = None
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path), "rb") as wf:
                rate = wf.getframerate()
                if rate > 0:
                    dur = wf.getnframes() / float(rate)
        except Exception:
            dur = None

    if dur is None:
        ffprobe = _find_tool("ffprobe")
        if ffprobe:
            try:
                res = subprocess.run(
                    [
                        ffprobe,
                        "-v",
                        "error",
                        "-show_entries",
                        "format=duration",
                        "-of",
                        "default=noprint_wrappers=1:nokey=1",
                        str(path),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    creationflags=CREATE_NO_WINDOW,
                )
                if res.returncode == 0 and res.stdout.strip():
                    dur = float(res.stdout.strip())
            except Exception:
                dur = None

    _DURATION_CACHE[cache_key] = dur
    return dur


class WindowsAudioPlayer:
    def __init__(self) -> None:
        self._winmm = getattr(ctypes, "windll", None)
        self._mci = self._winmm.winmm.mciSendStringW if self._winmm else None
        self._ffplay = _find_tool("ffplay")
        self._volume_pct: int = 85
        self._backend: str = ""  # "mci" | "ffplay" | "winrt" | "winsound"
        self._proc: subprocess.Popen[str] | None = None
        self._current_label: str = ""
        self._current_kind: str = ""  # "tarhim" | "alarm" | "test" | ""
        self._current_prayer: str = ""

    @property
    def current_label(self) -> str:
        return self._current_label if self.is_playing() else ""

    @property
    def current_kind(self) -> str:
        return self._current_kind if self.is_playing() else ""

    @property
    def current_prayer(self) -> str:
        return self._current_prayer if self.is_playing() else ""

    def _send_mci(self, command: str) -> tuple[int, str]:
        if not self._mci:
            return -1, ""
        buf = ctypes.create_unicode_buffer(256)
        err = int(self._mci(command, buf, 255, 0))
        return err, buf.value.strip()

    def play(
        self,
        file_path: str | pathlib.Path,
        volume_pct: int | None = None,
        label: str = "",
        kind: str = "alarm",
        prayer_id: str = "",
        start_sec: float = 0.0,
    ) -> bool:
        """Putar file audio (.mp3 / .wav / .m4a / .ogg) sekali sampai selesai (tanpa loop)."""
        self.stop()
        if volume_pct is not None:
            self._volume_pct = max(0, min(100, int(volume_pct)))
        start_sec = max(0.0, float(start_sec))

        path = pathlib.Path(file_path).resolve()
        if not path.exists():
            self._fallback_beep()
            return False

        self._current_label = label or path.name
        self._current_kind = kind
        self._current_prayer = prayer_id

        # 1. Gunakan FFplay jika tersedia (sangat stabil untuk MP3, WAV, M4A, OGG + volume + seek)
        if self._ffplay:
            cmd = [
                self._ffplay,
                "-nodisp",
                "-autoexit",
                "-loglevel",
                "quiet",
                "-volume",
                str(self._volume_pct),
            ]
            if start_sec > 0.5:
                cmd.extend(["-ss", f"{start_sec:.2f}"])
            cmd.append(str(path))
            try:
                self._proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=CREATE_NO_WINDOW,
                    text=True,
                )
                self._backend = "ffplay"
                return True
            except Exception:
                self._proc = None

        # 2. Coba Windows MCI (winmm.dll)
        err, _ = self._send_mci(f'open "{path}" type mpegvideo alias {ALIAS}')
        if err != 0:
            err, _ = self._send_mci(f'open "{path}" alias {ALIAS}')
        if err == 0:
            self._send_mci(f"set {ALIAS} time format milliseconds")
            vol_mci = max(0, min(1000, self._volume_pct * 10))
            self._send_mci(f"setaudio {ALIAS} volume to {vol_mci}")
            start_ms = int(start_sec * 1000)
            play_err, _ = self._send_mci(f"play {ALIAS} from {start_ms}")
            if play_err == 0:
                self._backend = "mci"
                return True
            self._send_mci(f"close {ALIAS}")

        # 3. Coba Windows 10/11 WinRT MediaPlayer bawaan sistem (untuk MP3 tanpa FFplay)
        if path.suffix.lower() in (".mp3", ".m4a", ".wma", ".aac", ".wav"):
            if self._start_winrt_player(path, start_sec=start_sec):
                self._backend = "winrt"
                return True

        # 4. Cadangan winsound untuk file WAV
        if path.suffix.lower() == ".wav":
            try:
                winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
                self._backend = "winsound"
                return True
            except Exception:
                pass

        self._current_kind = ""
        self._current_prayer = ""
        self._fallback_beep()
        return False

    def _start_winrt_player(self, path: pathlib.Path, start_sec: float = 0.0) -> bool:
        uri = path.as_uri().replace("'", "''")
        vol_float = f"{self._volume_pct / 100.0:.2f}"
        seek_part = (
            f"$mp.PlaybackSession.Position = [TimeSpan]::FromSeconds({start_sec:.2f}); "
            if start_sec > 0.5
            else ""
        )
        ps_script = (
            "[Windows.Media.Playback.MediaPlayer, Windows.Media.Playback, ContentType = WindowsRuntime] | Out-Null; "
            "[Windows.Media.Core.MediaSource, Windows.Media.Core, ContentType = WindowsRuntime] | Out-Null; "
            "$mp = New-Object Windows.Media.Playback.MediaPlayer; "
            f"$mp.Volume = {vol_float}; "
            f"$mp.Source = [Windows.Media.Core.MediaSource]::CreateFromUri([uri]::new('{uri}')); "
            f"{seek_part}"
            "$mp.Play(); "
            "while ($true) { "
            "  Start-Sleep -Milliseconds 300; "
            "  $st = $mp.PlaybackSession.PlaybackState; "
            "  if ($st -eq 'Paused' -and $mp.PlaybackSession.Position.TotalSeconds -gt 1 -and "
            "      $mp.PlaybackSession.Position -ge $mp.PlaybackSession.NaturalDuration) { break } "
            "}"
        )
        try:
            self._proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW,
                text=True,
            )
            return True
        except Exception:
            self._proc = None
            return False

    def set_volume(self, volume_pct: int) -> None:
        self._volume_pct = max(0, min(100, int(volume_pct)))
        if self._backend == "mci":
            vol_mci = max(0, min(1000, self._volume_pct * 10))
            self._send_mci(f"setaudio {ALIAS} volume to {vol_mci}")

    def stop(self) -> None:
        if self._proc is not None:
            try:
                if self._proc.poll() is None:
                    self._proc.terminate()
                    try:
                        self._proc.wait(timeout=1.0)
                    except subprocess.TimeoutExpired:
                        self._proc.kill()
            except Exception:
                pass
            self._proc = None

        if self._backend == "mci":
            self._send_mci(f"stop {ALIAS}")
            self._send_mci(f"close {ALIAS}")
        elif self._backend == "winsound":
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

        self._backend = ""
        self._current_label = ""
        self._current_kind = ""
        self._current_prayer = ""

    def is_playing(self) -> bool:
        if self._backend in ("ffplay", "winrt"):
            alive = self._proc is not None and self._proc.poll() is None
            if not alive and self._backend:
                self._backend = ""
                self._current_label = ""
                self._current_kind = ""
                self._current_prayer = ""
            return alive
        if self._backend == "mci":
            err, mode = self._send_mci(f"status {ALIAS} mode")
            alive = err == 0 and mode.lower() == "playing"
            if not alive:
                self._backend = ""
                self._current_label = ""
                self._current_kind = ""
                self._current_prayer = ""
            return alive
        if self._backend == "winsound":
            return True
        return False

    @staticmethod
    def _fallback_beep() -> None:
        try:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            pass
