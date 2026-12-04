"""
Helper lokasi folder agar aplikasi berjalan mulus baik saat dijalankan
sebagai skrip Python (.py) maupun setelah di-build menjadi .exe (PyInstaller).
"""

from __future__ import annotations

import os
import pathlib
import sys

IS_FROZEN: bool = bool(getattr(sys, "frozen", False))

# Folder tempat .exe (atau alarm_adzan.py) berada
APP_DIR: pathlib.Path = (
    pathlib.Path(sys.executable).resolve().parent
    if IS_FROZEN
    else pathlib.Path(__file__).resolve().parent
)

# Folder tempat aset bawaan PyInstaller diekstrak (_internal / _MEIPASS)
RESOURCE_DIR: pathlib.Path = pathlib.Path(getattr(sys, "_MEIPASS", APP_DIR)).resolve()


def _pick_writable_data_dir() -> pathlib.Path:
    """Pakai <APP_DIR>/data jika bisa ditulis, atau fallback ke %LOCALAPPDATA% jika di Program Files."""
    preferred = APP_DIR / "data"
    try:
        preferred.mkdir(parents=True, exist_ok=True)
        probe = preferred / ".write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return preferred
    except OSError:
        local_app = pathlib.Path(os.environ.get("LOCALAPPDATA", pathlib.Path.home()))
        fallback = local_app / "AlarmAdzanIndonesia" / "data"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


DATA_DIR: pathlib.Path = _pick_writable_data_dir()


def find_resource(*parts: str) -> pathlib.Path:
    """Cari aset baca-saja (audio, kota_indonesia.json, ikon) di APP_DIR lalu RESOURCE_DIR."""
    for base in (APP_DIR, RESOURCE_DIR):
        candidate = base.joinpath(*parts)
        if candidate.exists():
            return candidate
    return RESOURCE_DIR.joinpath(*parts)


SOUNDS_DIR: pathlib.Path = find_resource("sounds")
CITIES_FILE: pathlib.Path = find_resource("data", "kota_indonesia.json")
ICON_FILE: pathlib.Path = find_resource("data", "app_icon.ico")
CONFIG_FILE: pathlib.Path = DATA_DIR / "config.json"
CACHE_FILE: pathlib.Path = DATA_DIR / "cache_jadwal.json"
