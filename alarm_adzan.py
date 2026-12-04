"""
Aplikasi Desktop: Alarm Imsak, Tarhim & Jadwal Adzan Seluruh Indonesia (Serba Otomatis)
- Tema Apple Liquid Glass Midnight + Live Audio Visualizer (SIAGA / AUDIO AKTIF)
- Deteksi lokasi otomatis di seluruh Indonesia (517 Kota/Kabupaten) + panel lokasi buka-tutup
- Jadwal resmi Bimas Islam Kementerian Agama RI otomatis setiap hari & zona WIB/WITA/WIT otomatis
- Waktu Adzan Jumat otomatis tiap hari Jumat + Pengaturan Khusus Hari Jumat (durasi Tarhim, suara, atau senyap)
- Tarhim/Syiir otomatis: Subuh -60 mnt (1x), lainnya -30 mnt (atau khusus Jumat), mati tepat saat Adzan lalu sambung Adzan
- Otomatis berjalan saat Windows dinyalakan & tetap aktif di System Tray saat jendela ditutup
"""

from __future__ import annotations

import ctypes
import datetime as dt
import json
import math
import pathlib
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Any

from app_paths import CONFIG_FILE, DATA_DIR, ICON_FILE, SOUNDS_DIR
from audio_engine import WindowsAudioPlayer, get_audio_duration
from event_mute_ui import (
    CalendarPickerDialog,
    EventListDialog,
    JumatSettingsDialog,
    MutePrayerDialog,
    format_short_date,
)
from jadwal_service import (
    detect_current_city,
    format_tanggal_indo,
    get_city_now,
    get_schedule_for_date,
    load_cities,
)
from windows_tray import (
    SingleInstanceGuard,
    SystemTrayIcon,
    ensure_app_icon,
    is_startup_enabled,
    set_startup_enabled,
)

# Aktifkan ketajaman layar High-DPI di Windows 10/11
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

# Palet warna Apple Liquid Glass Midnight (selaras Web/PWA & APK Android)
BG_MAIN = "#090C10"
BG_CARD = "#111824"
BG_HERO = "#131D2E"
BG_ROW = "#141D2B"
BG_ROW_NEXT = "#172D4F"
BG_INPUT = "#0D1420"
BG_SEG = "#0B111B"
BG_PILL = "#192436"
BORDER = "#243247"
BORDER_HI = "#334766"
BLUE = "#3B82F6"
BLUE_SOFT = "#60A5FA"
BLUE_BG = "#192F52"
IOS_GREEN = "#30D158"
GREEN_BG = "#14452F"
GREEN_FG = "#DCFCE7"
EMERALD = "#34D399"
TEAL = "#38BDF8"
GOLD = "#FBBF24"
AMBER_BG = "#3D2B12"
AMBER_FG = "#FDE68A"
RED = "#FF453A"
RED_BG = "#3B181C"
TEXT = "#F8FAFC"
TEXT_2 = "#94A3B8"
TEXT_3 = "#64748B"

VIZ_COLORS = ("#34D399", "#2DD4BF", "#38BDF8", "#60A5FA", "#818CF8", "#A855F7", "#C084FC")
VIZ_IDLE_COLOR = "#4A6482"

FONT = "Segoe UI"
MONO = "Consolas"

TARHIM_DEFAULT_FILE = "tarhim_yasmara.mp3"
TARHIM_PRAYERS = ("subuh", "dzuhur", "ashar", "maghrib", "isya")

CUSTOM_AUDIO_LABEL = "Pilih file MP3/WAV sendiri..."
CUSTOM_TARHIM_ADZAN_LABEL = "Tarhim (MP3 Sendiri) → Adzan..."

# (label, tarhim_file | None | "__CUSTOM_TARHIM__", adzan_file | None | "__CUSTOM__" | "__AUTO_ADZAN__")
SOUND_PRESETS: list[tuple[str, str | None, str | None]] = [
    ("Tarhim Yasmara → Adzan Subuh", TARHIM_DEFAULT_FILE, "adzan_subuh.mp3"),
    ("Tarhim Yasmara → Adzan Umum", TARHIM_DEFAULT_FILE, "adzan_umum.mp3"),
    ("Tarhim Radio Yasmara saja", TARHIM_DEFAULT_FILE, None),
    ("Sirine Imsak Masjid", None, "imsak_sirine.wav"),
    ("Nada Lembut Imsak", None, "imsak_nada_lembut.wav"),
    ("Adzan Subuh - Mansour Al-Zahrani", None, "adzan_subuh.mp3"),
    ("Adzan Umum - Mishary Alafasy", None, "adzan_umum.mp3"),
    (CUSTOM_TARHIM_ADZAN_LABEL, "__CUSTOM_TARHIM__", "__AUTO_ADZAN__"),
    (CUSTOM_AUDIO_LABEL, None, "__CUSTOM__"),
]

IMSAK_SOUND_LABELS = [
    "Sirine Imsak Masjid",
    "Nada Lembut Imsak",
    "Tarhim Radio Yasmara saja",
    CUSTOM_AUDIO_LABEL,
]
JUMAT_SOUND_LABELS = [
    "Tarhim Yasmara → Adzan Umum",
    "Tarhim Radio Yasmara saja",
    "Adzan Umum - Mishary Alafasy",
    "Adzan Subuh - Mansour Al-Zahrani",
    CUSTOM_TARHIM_ADZAN_LABEL,
    CUSTOM_AUDIO_LABEL,
]
ADZAN_SOUND_LABELS = [label for label, _, _ in SOUND_PRESETS]
SOUND_SPEC: dict[str, tuple[str | None, str | None]] = {
    label: (t_file, a_file) for label, t_file, a_file in SOUND_PRESETS
}

# (id, nama, ikon, suara bawaan)
PRAYER_ITEMS = [
    ("imsak", "Imsak", "🌙", "Sirine Imsak Masjid"),
    ("subuh", "Subuh", "🌅", "Tarhim Yasmara → Adzan Subuh"),
    ("dzuhur", "Dzuhur", "☀", "Tarhim Yasmara → Adzan Umum"),
    ("ashar", "Ashar", "⛅", "Tarhim Yasmara → Adzan Umum"),
    ("maghrib", "Maghrib", "🌇", "Tarhim Yasmara → Adzan Umum"),
    ("isya", "Isya", "🌌", "Tarhim Yasmara → Adzan Umum"),
]
PRAYER_NAME = {p: n for p, n, _, _ in PRAYER_ITEMS}
PRAYER_DEFAULT_SOUND = {p: d for p, _, _, d in PRAYER_ITEMS}

IDLE_STATUS = "Otomatis aktif — Tarhim Subuh -60 mnt (1x), lainnya -30 mnt, sambung Adzan"
AUTO_REDETECT_SECONDS = 6 * 3600  # Cek ulang lokasi otomatis setiap 6 jam


def default_config() -> dict[str, Any]:
    return {
        "config_version": 4,
        "provinsi": "DKI Jakarta",
        "kabkota": "Kota Jakarta",
        "volume": 85,
        "auto_location": True,
        "auto_start": True,
        "mute_schedule": {},
        "jumat": {
            "use_custom": True,
            "enabled": True,
            "lead_min": 30,
            "sound_label": "Tarhim Yasmara → Adzan Umum",
            "custom_file": "",
            "custom_tarhim_file": "",
        },
        "alarms": {
            pid: {
                "enabled": True,
                "sound_label": snd,
                "custom_file": "",
                "custom_tarhim_file": "",
            }
            for pid, _, _, snd in PRAYER_ITEMS
        },
    }


def load_config() -> dict[str, Any]:
    cfg = default_config()
    if CONFIG_FILE.exists():
        try:
            saved = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                saved_ver = int(saved.get("config_version", 1))
                for k in ("provinsi", "kabkota", "volume", "auto_location", "auto_start"):
                    if k in saved:
                        cfg[k] = saved[k]
                if isinstance(saved.get("mute_schedule"), dict):
                    clean_ms: dict[str, dict[str, Any]] = {}
                    for d_str, info in saved["mute_schedule"].items():
                        if isinstance(info, dict) and isinstance(info.get("prayers"), list):
                            pr = [p for p in info["prayers"] if p in PRAYER_NAME]
                            if pr:
                                clean_ms[str(d_str)] = {
                                    "prayers": pr,
                                    "note": str(info.get("note", "")).strip(),
                                }
                    cfg["mute_schedule"] = clean_ms
                if isinstance(saved.get("jumat"), dict):
                    for jk in ("use_custom", "enabled", "lead_min", "sound_label", "custom_file", "custom_tarhim_file"):
                        if jk in saved["jumat"]:
                            cfg["jumat"][jk] = saved["jumat"][jk]
                for pid, pdata in (saved.get("alarms") or {}).items():
                    if pid in cfg["alarms"] and isinstance(pdata, dict):
                        for ak in ("enabled", "sound_label", "custom_file", "custom_tarhim_file"):
                            if ak in pdata:
                                cfg["alarms"][pid][ak] = pdata[ak]
                if saved_ver < 2:
                    for pid in TARHIM_PRAYERS:
                        cfg["alarms"][pid]["sound_label"] = PRAYER_DEFAULT_SOUND[pid]
                if saved_ver < 4:
                    cfg["config_version"] = 4
                    save_config(cfg)
        except Exception:
            pass
    for pid, pdata in cfg["alarms"].items():
        if pdata.get("sound_label") not in SOUND_SPEC:
            pdata["sound_label"] = CUSTOM_AUDIO_LABEL if pdata.get("custom_file") else PRAYER_DEFAULT_SOUND[pid]
    if cfg["jumat"].get("sound_label") not in SOUND_SPEC:
        cfg["jumat"]["sound_label"] = "Tarhim Yasmara → Adzan Umum"
    return cfg


def save_config(cfg: dict[str, Any]) -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def is_friday_date(d: dt.date | None) -> bool:
    return bool(d is not None and d.weekday() == 4)


def is_jumat_slot(pid: str, d: dt.date | None) -> bool:
    return pid == "dzuhur" and is_friday_date(d)


def prayer_display_name(pid: str, d: dt.date | None = None) -> str:
    if is_jumat_slot(pid, d):
        return "Jumat"
    return PRAYER_NAME.get(pid, pid)


def compute_tarhim_start_hhmm(adzan_hhmm: str, lead_min: int) -> str:
    """Hitung jam mulai Tarhim (HH:MM) secara dinamis = jam Adzan - lead_min menit."""
    parts = str(adzan_hhmm or "").split(":")
    if len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
        return "--:--"
    hh, mm = int(parts[0]), int(parts[1])
    total = (hh * 60 + mm - int(lead_min)) % 1440
    return f"{total // 60:02d}:{total % 60:02d}"


def tarhim_lead_minutes(pid: str, d: dt.date | None = None, cfg: dict[str, Any] | None = None) -> int:
    """Subuh: 60 menit (1 jam). Jumat khusus: sesuai pilihan (30/45/60m). Lainnya: 30 menit."""
    if pid == "subuh":
        return 60
    if cfg and (pid == "jumat" or is_jumat_slot(pid, d)):
        j = cfg.get("jumat") or {}
        if pid == "jumat" or j.get("use_custom", True):
            return int(j.get("lead_min", 30))
    return 30


class AlarmAdzanApp:
    def __init__(
        self,
        root: tk.Tk,
        start_hidden: bool = False,
        enable_tray: bool = True,
        sync_startup_registry: bool = True,
    ) -> None:
        self.root = root
        self.root.title("Alarm Imsak, Tarhim & Jadwal Adzan Indonesia")
        self.root.configure(bg=BG_MAIN)

        self.icon_path = ICON_FILE if ICON_FILE.exists() else ensure_app_icon(DATA_DIR / "app_icon.ico")
        try:
            self.root.iconbitmap(str(self.icon_path))
        except Exception:
            pass

        self.s = max(1.0, root.winfo_fpixels("1i") / 96.0)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w = min(self.px(1080), int(sw * 0.94))
        h = min(self.px(675), int(sh * 0.88))
        root.geometry(f"{w}x{h}+{(sw - w) // 2}+{max(14, (sh - h) // 4)}")
        root.minsize(min(self.px(960), w), min(self.px(600), h))

        self.audio = WindowsAudioPlayer()
        self.cities = load_cities()
        self.config = load_config()

        if sync_startup_registry and self.config.get("auto_start", True):
            set_startup_enabled(True, pathlib.Path(__file__).resolve())
        self._startup_active = is_startup_enabled() if sync_startup_registry else bool(self.config.get("auto_start", True))

        self.by_province: dict[str, list[dict[str, Any]]] = {}
        self.city_lookup: dict[str, dict[str, Any]] = {}
        for c in self.cities:
            self.by_province.setdefault(c["provinsi"], []).append(c)
            self.city_lookup[f"{c['kabkota']} — {c['provinsi']} ({c['zona']})"] = c
        self.provinces = sorted(self.by_province.keys())
        self.all_display_keys = sorted(self.city_lookup.keys())

        self.current_city = self._find_city(self.config["provinsi"], self.config["kabkota"])
        self.today_schedule: dict[str, str] = {}
        self.tomorrow_schedule: dict[str, str] = {}
        self.loaded_date: dt.date | None = None
        self.schedule_source = "Memuat jadwal..."
        self._location_note = ""
        self._last_auto_detect_ts = 0.0
        self._loc_drawer_open = False

        self.triggered_keys: set[str] = set()
        self.triggered_tarhim_keys: set[str] = set()
        self._active_tarhim_stop_dt: dt.datetime | None = None
        self._active_tarhim_prayer: str = ""

        self.active_popup: tk.Toplevel | None = None
        self._fetch_lock = threading.Lock()
        self._detect_lock = threading.Lock()
        self._ui_queue: queue.Queue[tuple[Any, ...]] = queue.Queue()
        self._cmd_queue: queue.Queue[str] = queue.Queue()

        self._ui_cache: dict[tuple[str, str], Any] = {}
        self._last_next_pid: str | None = "__init__"
        self._was_playing = False
        self._viz_phase = 0.0
        self._tray_hint_shown = False

        self.rows: dict[str, dict[str, Any]] = {}
        self.tray: SystemTrayIcon | None = None
        self.selected_event_date: dt.date = self._today_date()
        self._cleanup_past_mute_dates(self.selected_event_date)

        self._configure_styles()
        self._build_ui()
        self._sync_city_selectors()
        self._refresh_auto_loc_button()
        self._refresh_event_controls()
        self._refresh_all_rows_meta()

        if enable_tray:
            self.tray = SystemTrayIcon(
                icon_path=self.icon_path,
                tooltip=f"Alarm Adzan & Tarhim — {self.current_city['kabkota']}",
                on_show=lambda: self._cmd_queue.put("show"),
                on_detect_location=lambda: self._cmd_queue.put("detect"),
                on_stop_audio=lambda: self._cmd_queue.put("stop"),
                on_exit=lambda: self._cmd_queue.put("exit"),
            )
            self.tray.start()

        self.refresh_schedule_async(force_online=False)
        if self.config.get("auto_location", True):
            self.detect_location_async(silent=True)

        if start_hidden and self.tray is not None:
            self.root.withdraw()

        self._tick()
        self.root.protocol("WM_DELETE_WINDOW", self._on_window_close)

    # ------------------------------------------------------------------ util
    def px(self, v: float) -> int:
        return int(round(v * getattr(self, "s", 1.0)))

    def _set(self, widget: tk.Misc, **kw: Any) -> None:
        changed = {}
        for k, v in kw.items():
            key = (str(widget), k)
            if self._ui_cache.get(key) != v:
                self._ui_cache[key] = v
                changed[k] = v
        if changed:
            widget.configure(**changed)

    def _find_city(self, provinsi: str, kabkota: str) -> dict[str, Any]:
        for c in self.cities:
            if c["provinsi"].lower() == provinsi.lower() and c["kabkota"].lower() == kabkota.lower():
                return c
        for c in self.cities:
            if kabkota.lower() in c["kabkota"].lower():
                return c
        return self.cities[0]

    def _card(self, parent: tk.Misc, bg: str = BG_CARD, border: str = BORDER) -> tk.Frame:
        return tk.Frame(parent, bg=bg, highlightbackground=border, highlightthickness=1)

    def _button(self, parent: tk.Misc, text: str, command: Any, bg: str, fg: str,
                active: str, width: int | None = None, size: int = 9, padx: int = 11, pady: int = 4) -> tk.Button:
        return tk.Button(
            parent, text=text, command=command, bg=bg, fg=fg,
            activebackground=active, activeforeground="#FFFFFF", relief="flat", bd=0,
            font=(FONT, size, "bold"), padx=self.px(padx), pady=self.px(pady),
            cursor="hand2", width=width,
        )

    def _effective_cfg(self, pid: str, target_date: dt.date | None = None) -> dict[str, Any]:
        d = target_date if target_date is not None else self._today_date()
        if pid == "jumat":
            return self.config["jumat"]
        if is_jumat_slot(pid, d) and self.config["jumat"].get("use_custom", True):
            return self.config["jumat"]
        return self.config["alarms"][pid]

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Dark.TCombobox",
            fieldbackground=BG_INPUT, background=BG_PILL, foreground=TEXT,
            arrowcolor=BLUE_SOFT, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
            padding=self.px(4),
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", BG_INPUT), ("!disabled", BG_INPUT)],
            foreground=[("readonly", TEXT), ("!disabled", TEXT)],
            selectbackground=[("readonly", BG_INPUT), ("!disabled", BG_INPUT)],
            selectforeground=[("readonly", TEXT), ("!disabled", TEXT)],
        )
        style.configure(
            "Blue.Horizontal.TScale",
            background=BLUE_SOFT, troughcolor=BG_INPUT,
            bordercolor=BORDER, lightcolor=BLUE_SOFT, darkcolor=BLUE,
        )
        style.map("Blue.Horizontal.TScale", background=[("active", "#93C5FD")])
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.root.unbind_class("TCombobox", seq)
        self.root.option_add("*TCombobox*Listbox.background", BG_CARD)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", BLUE)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")
        self.root.option_add("*TCombobox*Listbox.font", (FONT, 9))

    # ------------------------------------------------------------------ UI (Apple Liquid Glass + Equalizer)
    def _build_ui(self) -> None:
        P = self.px
        outer = tk.Frame(self.root, bg=BG_MAIN, padx=P(16), pady=P(12))
        outer.pack(fill="both", expand=True)

        # ========== 1. LIQUID GLASS HERO + LIVE VISUALIZER + DRAWER LOKASI + KOTAK 1-2-3 ==========
        header = self._card(outer, bg=BG_HERO, border=BORDER_HI)
        header.pack(side="top", fill="x", pady=(0, P(10)))
        h_in = tk.Frame(header, bg=BG_HERO, padx=P(16), pady=P(12))
        h_in.pack(fill="x")

        # Baris atas hero: Pil Lokasi Interaktif (kiri) + Pil Live Audio Visualizer (kanan)
        top_row = tk.Frame(h_in, bg=BG_HERO)
        top_row.pack(fill="x", pady=(0, P(8)))

        self.btn_loc_pill = tk.Button(
            top_row, text="●  Memuat wilayah... ▾", command=self._toggle_loc_drawer,
            bg=BG_PILL, fg=TEXT, activebackground=BLUE_BG, activeforeground="#FFFFFF",
            relief="flat", bd=0, highlightbackground=BORDER_HI, highlightthickness=1,
            font=(FONT, 9, "bold"), padx=P(12), pady=P(4), cursor="hand2",
        )
        self.btn_loc_pill.pack(side="left")

        # Live Audio Visualizer Pill (7 bar equalizer + label SIAGA / AUDIO AKTIF)
        self.viz_frame = tk.Frame(
            top_row, bg=BG_PILL, highlightbackground=BORDER_HI, highlightthickness=1,
            padx=P(10), pady=P(4), cursor="hand2",
        )
        self.viz_frame.pack(side="right")

        self._viz_w, self._viz_h = P(44), P(16)
        self.viz_canvas = tk.Canvas(
            self.viz_frame, width=self._viz_w, height=self._viz_h,
            bg=BG_PILL, highlightthickness=0, bd=0, cursor="hand2",
        )
        self.viz_canvas.pack(side="left", padx=(0, P(7)))
        self._viz_bars: list[int] = []
        bar_w = max(3, P(3))
        gap = max(2, P(3))
        for i in range(7):
            x0 = P(1) + i * (bar_w + gap)
            bar_id = self.viz_canvas.create_rectangle(
                x0, self._viz_h - P(4), x0 + bar_w, self._viz_h,
                fill=VIZ_IDLE_COLOR, outline="",
            )
            self._viz_bars.append(bar_id)

        self.lbl_viz = tk.Label(
            self.viz_frame, text="SIAGA", font=(FONT, 8, "bold"),
            fg=TEXT_2, bg=BG_PILL, cursor="hand2",
        )
        self.lbl_viz.pack(side="left")
        for w_click in (self.viz_frame, self.viz_canvas, self.lbl_viz):
            w_click.bind("<Button-1>", lambda _e: self._on_viz_pill_click())

        # Panel Lokasi Buka-Tutup (tersembunyi rapi sampai pil lokasi diklik)
        self.loc_drawer = tk.Frame(
            h_in, bg=BG_INPUT, highlightbackground=BLUE, highlightthickness=1,
            padx=P(12), pady=P(9),
        )
        d_head = tk.Frame(self.loc_drawer, bg=BG_INPUT)
        d_head.pack(fill="x", pady=(0, P(7)))
        tk.Label(d_head, text="📍  Pilih Wilayah Indonesia (517 Kota/Kabupaten)",
                 font=(FONT, 8, "bold"), fg="#CBD5E1", bg=BG_INPUT).pack(side="left")

        self._button(d_head, "✕", lambda: self._set_loc_drawer(False),
                     BG_PILL, TEXT_2, BORDER_HI, size=8, padx=8, pady=2).pack(side="right")
        self._button(d_head, "⟳ Sync", self._on_manual_refresh,
                     BG_PILL, BLUE_SOFT, BLUE_BG, size=8, padx=9, pady=2).pack(side="right", padx=(0, P(6)))
        self.btn_auto_loc = tk.Button(
            d_head, relief="flat", bd=0, font=(FONT, 8, "bold"),
            padx=P(9), pady=P(2), cursor="hand2", command=self._toggle_auto_location,
        )
        self.btn_auto_loc.pack(side="right", padx=(0, P(6)))

        d_grid = tk.Frame(self.loc_drawer, bg=BG_INPUT)
        d_grid.pack(fill="x")
        d_grid.grid_columnconfigure(1, weight=3)
        d_grid.grid_columnconfigure(3, weight=2)
        d_grid.grid_columnconfigure(5, weight=2)

        def lbl_loc(text: str, col: int) -> None:
            tk.Label(d_grid, text=text, font=(FONT, 8, "bold"), fg=TEXT_2,
                     bg=BG_INPUT).grid(row=0, column=col, sticky="w", padx=(0 if col == 0 else P(10), P(5)))

        lbl_loc("🔍 Cari:", 0)
        self.search_var = tk.StringVar()
        self.cmb_search = ttk.Combobox(d_grid, textvariable=self.search_var, values=self.all_display_keys,
                                       style="Dark.TCombobox", font=(FONT, 9), width=12)
        self.cmb_search.grid(row=0, column=1, sticky="ew")
        self.cmb_search.bind("<KeyRelease>", self._on_search_type)
        self.cmb_search.bind("<<ComboboxSelected>>", self._on_search_selected)

        lbl_loc("Provinsi:", 2)
        self.prov_var = tk.StringVar()
        self.cmb_prov = ttk.Combobox(d_grid, textvariable=self.prov_var, values=self.provinces,
                                     state="readonly", style="Dark.TCombobox", font=(FONT, 9), width=10)
        self.cmb_prov.grid(row=0, column=3, sticky="ew")
        self.cmb_prov.bind("<<ComboboxSelected>>", self._on_province_selected)

        lbl_loc("Wilayah:", 4)
        self.city_var = tk.StringVar()
        self.cmb_city = ttk.Combobox(d_grid, textvariable=self.city_var, state="readonly",
                                     style="Dark.TCombobox", font=(FONT, 9), width=10)
        self.cmb_city.grid(row=0, column=5, sticky="ew")
        self.cmb_city.bind("<<ComboboxSelected>>", self._on_city_selected)

        # Baris tengah hero: Jam Besar Lock-Screen (kiri) + Kapsul Countdown Biru & Meta (kanan)
        mid_row = tk.Frame(h_in, bg=BG_HERO)
        mid_row.pack(fill="x", pady=(P(2), P(10)))

        clock_col = tk.Frame(mid_row, bg=BG_HERO)
        clock_col.pack(side="left", anchor="w")
        self.lbl_date = tk.Label(clock_col, text="Memuat tanggal...", font=(FONT, 9),
                                 fg="#CBD5E1", bg=BG_HERO, anchor="w")
        self.lbl_date.pack(anchor="w")
        self.lbl_clock = tk.Label(clock_col, text="00:00:00", font=(FONT, 30, "normal"),
                                  fg="#FFFFFF", bg=BG_HERO, anchor="w")
        self.lbl_clock.pack(anchor="w")

        status_col = tk.Frame(mid_row, bg=BG_HERO)
        status_col.pack(side="right", anchor="e")

        cd_pill = tk.Frame(status_col, bg=BLUE_BG, highlightbackground=BLUE, highlightthickness=1,
                           padx=P(14), pady=P(5))
        cd_pill.pack(anchor="e")
        self.lbl_next_title = tk.Label(cd_pill, text="WAKTU BERIKUTNYA", font=(FONT, 8, "bold"),
                                       fg="#BFDBFE", bg=BLUE_BG)
        self.lbl_next_title.pack(side="left", padx=(0, P(10)))
        self.lbl_countdown = tk.Label(cd_pill, text="--:--:--", font=(MONO, 13, "bold"),
                                      fg="#FFFFFF", bg=BLUE_BG)
        self.lbl_countdown.pack(side="left")

        self.lbl_terbit_dhuha = tk.Label(status_col, text="Terbit --:--  •  Dhuha --:--  •  WIB",
                                         font=(FONT, 8), fg=TEXT_2, bg=BG_HERO, anchor="e")
        self.lbl_terbit_dhuha.pack(anchor="e", pady=(P(5), 0))
        self.lbl_source = tk.Label(status_col, text="Sumber: Kemenag RI",
                                   font=(FONT, 8), fg=TEXT_3, bg=BG_HERO, anchor="e")
        self.lbl_source.pack(anchor="e")

        # Baris bawah hero: Kotak 1, 2, 3 — 1 Lapis Segmented Tray ala iOS
        evt_tray = tk.Frame(h_in, bg=BG_SEG, highlightbackground=BORDER, highlightthickness=1,
                            padx=P(4), pady=P(4))
        evt_tray.pack(fill="x")
        for col in range(3):
            evt_tray.grid_columnconfigure(col, weight=1, uniform="evt")

        def make_evt_seg(col: int, caption: str, cmd: Any) -> tuple[tk.Frame, tk.Label, tk.Button]:
            seg = tk.Frame(evt_tray, bg=BG_ROW, highlightbackground=BG_ROW, highlightthickness=1,
                           padx=P(8), pady=P(4), cursor="hand2")
            seg.grid(row=0, column=col, padx=(0 if col == 0 else P(4), 0), sticky="nsew")
            lbl = tk.Label(seg, text=caption, font=(FONT, 7, "bold"), fg=TEXT_2, bg=BG_ROW, cursor="hand2")
            lbl.pack(fill="x")
            btn = tk.Button(
                seg, text="", command=cmd, bg=BG_ROW, fg=TEXT,
                activebackground=BG_PILL, activeforeground="#FFFFFF",
                relief="flat", bd=0, font=(FONT, 9, "bold"), pady=P(1), cursor="hand2",
            )
            btn.pack(fill="x")
            seg.bind("<Button-1>", lambda _e, c=cmd: c())
            lbl.bind("<Button-1>", lambda _e, c=cmd: c())
            return seg, lbl, btn

        self.seg_evt_date, self.lbl_evt_date_cap, self.btn_evt_date = make_evt_seg(
            0, "1. TANGGAL ACARA", self._open_calendar_dialog
        )
        self.seg_evt_prayers, self.lbl_evt_prayers_cap, self.btn_evt_prayers = make_evt_seg(
            1, "2. MATIKAN WAKTU", self._open_mute_dialog
        )
        self.seg_evt_list, self.lbl_evt_list_cap, self.btn_evt_list = make_evt_seg(
            2, "3. DAFTAR ACARA", self._open_event_list_dialog
        )

        # ========== 3. FOOTER AUDIO & STATUS BAR (dipack bottom terlebih dahulu) ==========
        self.lbl_status = tk.Label(outer, text=IDLE_STATUS, anchor="w", font=(FONT, 8),
                                   fg=TEXT_2, bg=BG_MAIN)
        self.lbl_status.pack(side="bottom", fill="x", pady=(P(5), 0))

        footer = self._card(outer, bg=BG_CARD, border=BORDER)
        footer.pack(side="bottom", fill="x")
        f_in = tk.Frame(footer, bg=BG_CARD)
        f_in.pack(fill="x", padx=P(14), pady=P(7))
        f_in.grid_columnconfigure(4, weight=1)

        tk.Label(f_in, text="🔊 Volume", font=(FONT, 9, "bold"), fg="#CBD5E1",
                 bg=BG_CARD).grid(row=0, column=0, sticky="w")
        self.vol_var = tk.IntVar(value=int(self.config.get("volume", 85)))
        ttk.Scale(f_in, from_=0, to=100, orient="horizontal", variable=self.vol_var,
                  length=P(165), style="Blue.Horizontal.TScale",
                  command=self._on_volume_change).grid(row=0, column=1, padx=(P(10), P(6)))
        self.lbl_vol_pct = tk.Label(f_in, text=f"{self.vol_var.get()}%", width=5, anchor="w",
                                    font=(MONO, 10, "bold"), fg=BLUE_SOFT, bg=BG_CARD)
        self.lbl_vol_pct.grid(row=0, column=2, sticky="w")

        self.startup_var = tk.BooleanVar(value=self._startup_active)
        tk.Checkbutton(
            f_in,
            text="Jalan otomatis saat Windows hidup (System Tray)",
            variable=self.startup_var,
            command=self._on_startup_toggled,
            bg=BG_CARD, fg=TEXT_2, selectcolor=BG_INPUT,
            activebackground=BG_CARD, activeforeground=TEXT,
            font=(FONT, 8),
        ).grid(row=0, column=3, padx=(P(12), 0), sticky="w")

        self._button(f_in, "Keluar", self._quit_app,
                     BG_PILL, TEXT_2, BORDER_HI, size=8, padx=10, pady=4).grid(row=0, column=5, padx=(0, P(8)), sticky="e")

        self.btn_stop = self._button(f_in, "⏹  Hentikan", self.stop_alarm_audio,
                                     RED_BG, "#FCA5A5", RED, size=9, padx=14, pady=4)
        self.btn_stop.grid(row=0, column=6, sticky="e")

        # ========== 2. TABEL JADWAL SHOLAT (Toolbar Jumat + Daftar Inset Glass) ==========
        table_card = self._card(outer, bg=BG_CARD, border=BORDER)
        table_card.pack(side="top", fill="both", expand=True, pady=(0, P(9)))

        # Toolbar atas tabel: JADWAL HARI INI + badge JUMAT + pil Pengaturan Khusus Jumat
        tbar = tk.Frame(table_card, bg="#141E2E", padx=P(14), pady=P(7))
        tbar.pack(fill="x")
        tk.Label(tbar, text="JADWAL HARI INI", font=(FONT, 8, "bold"), fg=TEXT_2,
                 bg="#141E2E").pack(side="left")
        self.lbl_friday_badge = tk.Label(
            tbar, text="🕌 JUMAT", font=(FONT, 7, "bold"),
            fg="#86EFAC", bg=GREEN_BG, padx=P(7), pady=P(2),
        )
        # dipack dinamis saat hari Jumat di _refresh_jumat_toolbar()

        self.btn_jumat_cfg = tk.Button(
            tbar, text="🕌 Jumat: -30m → Adzan ▾", command=self._open_jumat_dialog,
            bg=BLUE_BG, fg="#DBEAFE", activebackground=BLUE, activeforeground="#FFFFFF",
            relief="flat", bd=0, font=(FONT, 8, "bold"), padx=P(11), pady=P(3), cursor="hand2",
        )
        self.btn_jumat_cfg.pack(side="right")

        tk.Frame(table_card, bg=BORDER, height=1).pack(fill="x")

        tbl = tk.Frame(table_card, bg=BG_CARD)
        tbl.pack(fill="both", expand=True, padx=P(10), pady=P(6))

        columns = [
            (0, "", 34, 0, "center"),
            (1, "WAKTU SHOLAT", 148, 0, "w"),
            (2, "TARHIM MULAI", 132, 0, "center"),
            (3, "JAM", 82, 0, "center"),
            (4, "ALARM", 92, 0, "center"),
            (5, "SUARA TARHIM & ADZAN / IMSAK", 250, 1, "w"),
            (6, "UJI", 82, 0, "center"),
        ]
        for col, title, minw, weight, anchor in columns:
            tbl.grid_columnconfigure(col, minsize=P(minw), weight=weight)
            tk.Label(tbl, text=title, font=(FONT, 7, "bold"), fg=TEXT_3, bg=BG_CARD,
                     anchor=anchor).grid(row=0, column=col, sticky="ew", padx=P(6), pady=(0, P(3)))
        tk.Frame(tbl, bg=BORDER, height=1).grid(row=1, column=0, columnspan=7, sticky="ew", pady=(0, P(3)))

        for i, (pid, pname, icon, _) in enumerate(PRAYER_ITEMS):
            r = 2 + i
            tbl.grid_rowconfigure(r, weight=1, minsize=P(44))

            bgf = tk.Frame(tbl, bg=BG_ROW, highlightbackground=BORDER, highlightthickness=1)
            bgf.grid(row=r, column=0, columnspan=7, sticky="nsew", pady=P(2))

            lbl_icon = tk.Label(tbl, text=icon, font=("Segoe UI Emoji", 12), fg="#CBD5E1", bg=BG_ROW)
            lbl_icon.grid(row=r, column=0, padx=(P(6), 0))

            name_wrap = tk.Frame(tbl, bg=BG_ROW)
            name_wrap.grid(row=r, column=1, sticky="w", padx=P(6))
            lbl_name = tk.Label(name_wrap, text=pname, font=(FONT, 11, "bold"), fg=TEXT, bg=BG_ROW, anchor="w")
            lbl_name.pack(side="left")
            lbl_badge = tk.Label(name_wrap, text="", font=(FONT, 7, "bold"), bg=BG_ROW, fg=TEXT, padx=P(5), pady=P(1))
            lbl_badge.pack(side="left", padx=(P(6), 0))
            lbl_badge.pack_forget()

            lbl_tarhim = tk.Label(tbl, text="—", font=(MONO, 9, "bold"), fg=TEXT_3, bg=BG_ROW)
            lbl_tarhim.grid(row=r, column=2, padx=P(6))

            lbl_time = tk.Label(tbl, text="--:--", font=(MONO, 15, "bold"),
                                fg=GOLD if pid == "imsak" else TEXT, bg=BG_ROW)
            lbl_time.grid(row=r, column=3)

            btn_toggle = tk.Button(tbl, width=9, relief="flat", bd=0, font=(FONT, 8, "bold"),
                                   cursor="hand2", pady=P(4), command=lambda p=pid: self._toggle_alarm(p))
            btn_toggle.grid(row=r, column=4)

            sound_var = tk.StringVar()
            choices = IMSAK_SOUND_LABELS if pid == "imsak" else ADZAN_SOUND_LABELS
            cmb_sound = ttk.Combobox(tbl, textvariable=sound_var, values=choices, state="readonly",
                                     style="Dark.TCombobox", font=(FONT, 9), width=10)
            cmb_sound.grid(row=r, column=5, sticky="ew", padx=P(8))
            cmb_sound.bind("<<ComboboxSelected>>", lambda e, p=pid: self._on_sound_selected(p))

            btn_test = self._button(tbl, "▶ Uji", lambda p=pid: self._test_prayer_sound(p),
                                    BG_PILL, TEXT, BLUE_BG, width=6, size=8, padx=6, pady=4)
            btn_test.grid(row=r, column=6)

            self.rows[pid] = {
                "bg": bgf, "lbl_icon": lbl_icon, "name_wrap": name_wrap,
                "lbl_name": lbl_name, "lbl_badge": lbl_badge,
                "lbl_tarhim": lbl_tarhim, "lbl_time": lbl_time,
                "btn_toggle": btn_toggle, "cmb_sound": cmb_sound,
                "sound_var": sound_var, "btn_test": btn_test,
                "badge_shown": False,
            }

    # ------------------------------------------------------------------ lokasi & drawer buka-tutup
    def _set_loc_drawer(self, open_drawer: bool) -> None:
        if open_drawer == self._loc_drawer_open:
            return
        self._loc_drawer_open = open_drawer
        if open_drawer:
            self.loc_drawer.pack(fill="x", pady=(0, self.px(8)), after=self.btn_loc_pill.master)
            self._set(self.btn_loc_pill, bg=BLUE_BG, highlightbackground=BLUE)
        else:
            self.loc_drawer.pack_forget()
            self._set(self.btn_loc_pill, bg=BG_PILL, highlightbackground=BORDER_HI)
        self._sync_city_selectors()

    def _toggle_loc_drawer(self) -> None:
        self._set_loc_drawer(not self._loc_drawer_open)

    def _refresh_auto_loc_button(self) -> None:
        on = bool(self.config.get("auto_location", True))
        self._set(
            self.btn_auto_loc,
            text="📍 Otomatis" if on else "📍 Manual",
            bg=GREEN_BG if on else BG_PILL,
            fg=GREEN_FG if on else TEXT_2,
            activebackground=IOS_GREEN if on else BORDER_HI,
        )

    def _toggle_auto_location(self) -> None:
        new_val = not bool(self.config.get("auto_location", True))
        self.config["auto_location"] = new_val
        save_config(self.config)
        self._refresh_auto_loc_button()
        if new_val:
            self.detect_location_async(silent=False)
        else:
            self._location_note = ""
            self._sync_city_selectors()

    def _on_manual_refresh(self) -> None:
        if self.config.get("auto_location", True):
            self.detect_location_async(silent=False, force_schedule_refresh=True)
        else:
            self.refresh_schedule_async(force_online=True)

    def detect_location_async(self, silent: bool = True, force_schedule_refresh: bool = False) -> None:
        self._last_auto_detect_ts = time.monotonic()
        if not silent:
            self._status("📍 Mendeteksi lokasi otomatis di Indonesia...", TEAL)

        def worker() -> None:
            with self._detect_lock:
                matched, note = detect_current_city(self.cities, timeout=6)
            self._ui_queue.put(("location", matched, note, silent, force_schedule_refresh))

        threading.Thread(target=worker, daemon=True).start()

    def _sync_city_selectors(self) -> None:
        c = self.current_city
        self.prov_var.set(c["provinsi"])
        self.cmb_city["values"] = [x["kabkota"] for x in self.by_province.get(c["provinsi"], [])]
        self.city_var.set(c["kabkota"])
        tag = " • Otomatis" if self.config.get("auto_location", True) else ""
        arrow = "▴" if self._loc_drawer_open else "▾"
        self._set(self.btn_loc_pill, text=f"●  {c['kabkota']}, {c['provinsi']}{tag}  {arrow}")
        if self.tray is not None:
            self.tray.update_tooltip(f"Alarm Adzan & Tarhim — {c['kabkota']} ({c['zona']})")

    def _on_search_type(self, event: tk.Event) -> None:
        if event.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            return
        q = self.search_var.get().strip().lower()
        matches = [k for k in self.all_display_keys if q in k.lower()] if q else self.all_display_keys
        self.cmb_search["values"] = matches[:60] if matches else self.all_display_keys[:20]

    def _on_search_selected(self, _e: Any = None) -> None:
        chosen = self.search_var.get()
        if chosen in self.city_lookup:
            self.current_city = self.city_lookup[chosen]
            self._apply_selected_city(manual=True)
            self._set_loc_drawer(False)

    def _on_province_selected(self, _e: Any = None) -> None:
        lst = self.by_province.get(self.prov_var.get(), [])
        if lst:
            self.current_city = lst[0]
            self._apply_selected_city(manual=True)

    def _on_city_selected(self, _e: Any = None) -> None:
        self.current_city = self._find_city(self.prov_var.get(), self.city_var.get())
        self._apply_selected_city(manual=True)
        self._set_loc_drawer(False)

    def _apply_selected_city(self, manual: bool = False) -> None:
        if manual:
            self.config["auto_location"] = False
            self._location_note = ""
            self._refresh_auto_loc_button()
        self.config["provinsi"] = self.current_city["provinsi"]
        self.config["kabkota"] = self.current_city["kabkota"]
        save_config(self.config)
        self._sync_city_selectors()
        if self.audio.is_playing() and self.audio.current_kind == "tarhim":
            self.stop_alarm_audio()
        self.refresh_schedule_async(force_online=False)

    # ------------------------------------------------------------------ jadwal & Jumat
    def refresh_schedule_async(self, force_online: bool = False) -> None:
        city = dict(self.current_city)
        now_city = get_city_now(int(city["utc_offset"]), use_system_clock=False)
        today_d = now_city.date()
        tomorrow_d = today_d + dt.timedelta(days=1)
        self._set(self.lbl_date, text=format_tanggal_indo(today_d))
        self._set(self.lbl_source, text="Memuat jadwal resmi Kemenag RI...")

        def worker() -> None:
            with self._fetch_lock:
                s_today, src = get_schedule_for_date(city, today_d, force_refresh=force_online)
                s_tmrw, _ = get_schedule_for_date(city, tomorrow_d, force_refresh=False)
            self._ui_queue.put(("schedule", city, today_d, s_today, s_tmrw, src))

        threading.Thread(target=worker, daemon=True).start()

    def _drain_queues(self) -> None:
        while True:
            try:
                cmd = self._cmd_queue.get_nowait()
            except queue.Empty:
                break
            if cmd == "show":
                self._show_window()
            elif cmd == "detect":
                self.config["auto_location"] = True
                save_config(self.config)
                self._refresh_auto_loc_button()
                self.detect_location_async(silent=False, force_schedule_refresh=True)
            elif cmd == "stop":
                self.stop_alarm_audio()
            elif cmd == "exit":
                self._quit_app()
                return

        while True:
            try:
                msg = self._ui_queue.get_nowait()
            except queue.Empty:
                break
            kind = msg[0]
            if kind == "schedule":
                _, city, today_d, s_today, s_tmrw, src = msg
                if city["kabkota"] != self.current_city["kabkota"]:
                    continue
                self.loaded_date = today_d
                self.today_schedule = s_today
                self.tomorrow_schedule = s_tmrw
                self.schedule_source = src
                self._update_schedule_labels()
            elif kind == "location":
                _, matched, note, silent, force_sched = msg
                self._location_note = note if matched else ""
                if matched is not None:
                    changed = (
                        matched["provinsi"] != self.current_city["provinsi"]
                        or matched["kabkota"] != self.current_city["kabkota"]
                    )
                    self.current_city = matched
                    self.config["provinsi"] = matched["provinsi"]
                    self.config["kabkota"] = matched["kabkota"]
                    save_config(self.config)
                    self._sync_city_selectors()
                    if changed or force_sched:
                        self.refresh_schedule_async(force_online=force_sched)
                    else:
                        self._update_schedule_labels()
                    if not silent:
                        self._status(f"📍 {note} → {matched['kabkota']}, {matched['provinsi']}", TEAL)
                elif not silent:
                    self._status(note, TEXT_2)
                    if force_sched:
                        self.refresh_schedule_async(force_online=True)

    def _refresh_jumat_toolbar(self) -> None:
        today_d = self.loaded_date or self._today_date()
        is_fri = is_friday_date(today_d)
        if is_fri and not self.lbl_friday_badge.winfo_ismapped():
            self.lbl_friday_badge.pack(side="left", padx=(self.px(8), 0))
        elif not is_fri and self.lbl_friday_badge.winfo_ismapped():
            self.lbl_friday_badge.pack_forget()

        j = self.config["jumat"]
        t_spec, a_spec = SOUND_SPEC.get(j.get("sound_label", ""), (None, None))
        lead = int(j.get("lead_min", 30))
        lead_txt = "-1j" if lead == 60 else f"-{lead}m"
        if not j.get("use_custom", True):
            txt, bg, fg = "🕌 Jumat: Ikut Dzuhur ▾", BLUE_BG, "#DBEAFE"
        elif not j.get("enabled", True):
            txt, bg, fg = "🔇 Jumat: Senyap (Muadzin) ▾", AMBER_BG, AMBER_FG
        elif t_spec and a_spec:
            txt, bg, fg = f"🕌 Jumat: {lead_txt} → Adzan ▾", BLUE_BG, "#DBEAFE"
        elif t_spec and not a_spec:
            txt, bg, fg = f"🕌 Jumat: Tarhim {lead_txt} ▾", BLUE_BG, "#DBEAFE"
        else:
            txt, bg, fg = "🕌 Jumat: Adzan saja ▾", BLUE_BG, "#DBEAFE"
        self._set(self.btn_jumat_cfg, text=txt, bg=bg, fg=fg)

    def _refresh_all_rows_meta(self) -> None:
        self._refresh_jumat_toolbar()
        today_d = self.loaded_date or self._today_date()
        for pid, pname, icon, _ in PRAYER_ITEMS:
            row = self.rows[pid]
            is_fri_row = is_jumat_slot(pid, today_d)
            self._set(row["lbl_icon"], text="🕌" if is_fri_row else icon)
            self._set(row["lbl_name"], text="Jumat" if is_fri_row else pname)
            choices = (
                IMSAK_SOUND_LABELS if pid == "imsak"
                else (JUMAT_SOUND_LABELS if (is_fri_row and self.config["jumat"].get("use_custom", True)) else ADZAN_SOUND_LABELS)
            )
            row["cmb_sound"]["values"] = choices
            self._refresh_toggle(pid)
            self._refresh_sound_display(pid)
        self._last_next_pid = "__refresh__"

    def _update_schedule_labels(self) -> None:
        today_d = self.loaded_date or self._today_date()
        self._set(self.lbl_date, text=format_tanggal_indo(today_d))
        src_txt = f"Sumber: {self.schedule_source}"
        if self._location_note:
            src_txt += f"  •  {self._location_note}"
        self._set(self.lbl_source, text=src_txt)
        utc = int(self.current_city.get("utc_offset", 7))
        zona = self.current_city.get("zona", "WIB")
        self._set(
            self.lbl_terbit_dhuha,
            text=f"Terbit {self.today_schedule.get('terbit', '--:--')}  •  "
                 f"Dhuha {self.today_schedule.get('dhuha', '--:--')}  •  {zona} (UTC+{utc})",
        )
        for pid in PRAYER_NAME:
            self._set(self.rows[pid]["lbl_time"], text=self.today_schedule.get(pid, "--:--"))
        self._refresh_all_rows_meta()

    def _open_jumat_dialog(self) -> None:
        def browse_jumat(is_tarhim: bool) -> str:
            title = (
                "Pilih file Tarhim/Murottal MP3 khusus Hari Jumat"
                if is_tarhim
                else "Pilih file suara Adzan khusus Hari Jumat"
            )
            return filedialog.askopenfilename(
                parent=self.root,
                title=title,
                filetypes=[("File Audio", "*.mp3 *.wav *.m4a *.ogg *.wma"), ("Semua File", "*.*")],
            )

        def test_jumat(chosen_label: str) -> None:
            prev = self.config["jumat"]["sound_label"]
            self.config["jumat"]["sound_label"] = chosen_label
            try:
                t_path = self._row_tarhim_path("jumat")
                a_path = self._row_adzan_path("jumat")
                path = t_path if t_path is not None else a_path
                if path and self.audio.play(path, volume_pct=self.vol_var.get(), label="Uji Jumat", kind="test", prayer_id="dzuhur"):
                    self._status(f"🔊 Memutar uji suara khusus Hari Jumat — {path.name}", TEAL)
            finally:
                self.config["jumat"]["sound_label"] = prev

        def save_jumat(new_cfg: dict[str, Any]) -> None:
            self.config["jumat"].update(new_cfg)
            save_config(self.config)
            self._refresh_all_rows_meta()
            if not self.config["jumat"].get("use_custom", True):
                self._status("✅ Hari Jumat mengikuti pengaturan Dzuhur biasa.", EMERALD)
            elif not self.config["jumat"].get("enabled", True):
                self._status("🔇 Pengaturan Jumat disimpan: alarm otomatis senyap tiap Hari Jumat.", GOLD)
            else:
                lead = int(self.config["jumat"].get("lead_min", 30))
                self._status(
                    f"🕌 Pengaturan Jumat disimpan: Tarhim -{lead}m ({self.config['jumat'].get('sound_label')})",
                    EMERALD,
                )

        JumatSettingsDialog(
            parent=self.root,
            jumat_cfg=self.config["jumat"],
            sound_choices=JUMAT_SOUND_LABELS,
            custom_audio_label=CUSTOM_AUDIO_LABEL,
            custom_tarhim_label=CUSTOM_TARHIM_ADZAN_LABEL,
            on_browse_custom=browse_jumat,
            on_test=test_jumat,
            on_save=save_jumat,
            scale=self.s,
            icon_path=str(self.icon_path),
        )

    # ------------------------------------------------------------------ resolusi suara per baris
    def _row_tarhim_path(self, pid: str, target_date: dt.date | None = None) -> pathlib.Path | None:
        if pid != "jumat" and pid not in TARHIM_PRAYERS:
            return None
        p_cfg = self._effective_cfg(pid, target_date)
        t_spec, _ = SOUND_SPEC.get(p_cfg.get("sound_label", ""), (None, None))
        if not t_spec:
            return None
        if t_spec == "__CUSTOM_TARHIM__":
            custom = p_cfg.get("custom_tarhim_file", "")
            if custom and pathlib.Path(custom).exists():
                return pathlib.Path(custom)
            return SOUNDS_DIR / TARHIM_DEFAULT_FILE
        return SOUNDS_DIR / t_spec

    def _row_adzan_path(self, pid: str, target_date: dt.date | None = None) -> pathlib.Path | None:
        p_cfg = self._effective_cfg(pid, target_date)
        s_label = p_cfg.get("sound_label", "")
        t_spec, a_spec = SOUND_SPEC.get(s_label, (None, None))
        if pid == "imsak" and a_spec is None and t_spec:
            return SOUNDS_DIR / t_spec
        if a_spec is None:
            return None
        if a_spec == "__CUSTOM__":
            custom = p_cfg.get("custom_file", "")
            if custom and pathlib.Path(custom).exists():
                return pathlib.Path(custom)
        elif a_spec == "__AUTO_ADZAN__":
            return SOUNDS_DIR / ("adzan_subuh.mp3" if pid == "subuh" else "adzan_umum.mp3")
        elif (SOUNDS_DIR / a_spec).exists():
            return SOUNDS_DIR / a_spec
        fallback = {"imsak": "imsak_sirine.wav", "subuh": "adzan_subuh.mp3"}.get(pid, "adzan_umum.mp3")
        return SOUNDS_DIR / fallback

    def _refresh_tarhim_cell(self, pid: str) -> None:
        today_d = self.loaded_date or self._today_date()
        lbl = self.rows[pid]["lbl_tarhim"]
        if self._row_tarhim_path(pid, today_d) is None:
            self._set(lbl, text="—", fg=TEXT_3)
            return
        lead = tarhim_lead_minutes(pid, today_d, self.config)
        start_hhmm = compute_tarhim_start_hhmm(self.today_schedule.get(pid, "--:--"), lead)
        suffix = "-1j" if lead == 60 else f"-{lead}m"
        muted_today = self.is_prayer_muted_on(today_d.strftime("%Y-%m-%d"), pid)
        on = bool(self._effective_cfg(pid, today_d).get("enabled", True)) and not muted_today
        self._set(lbl, text=f"{start_hhmm} ({suffix})", fg="#93C5FD" if on else TEXT_3)

    # ------------------------------------------------------------------ jadwal acara (kotak 1, 2, 3)
    def _today_date(self) -> dt.date:
        utc = int(self.current_city.get("utc_offset", 7))
        return get_city_now(utc, use_system_clock=False).date()

    def _cleanup_past_mute_dates(self, today: dt.date) -> None:
        today_str = today.strftime("%Y-%m-%d")
        ms = self.config.setdefault("mute_schedule", {})
        expired = [k for k in ms if k < today_str or not ms[k].get("prayers")]
        if expired:
            for k in expired:
                ms.pop(k, None)
            save_config(self.config)

    def is_prayer_muted_on(self, date_str: str, pid: str) -> bool:
        entry = self.config.get("mute_schedule", {}).get(date_str)
        if not isinstance(entry, dict):
            return False
        return pid in (entry.get("prayers") or [])

    def set_mute_for_date(self, target_date: dt.date, prayers: list[str], note: str = "") -> None:
        d_str = target_date.strftime("%Y-%m-%d")
        ms = self.config.setdefault("mute_schedule", {})
        clean_prayers = [p for p in PRAYER_NAME if p in prayers]
        if clean_prayers:
            ms[d_str] = {"prayers": clean_prayers, "note": note.strip()}
        else:
            ms.pop(d_str, None)
        save_config(self.config)
        today_str = self._today_date().strftime("%Y-%m-%d")
        if (
            d_str == today_str
            and self.audio.is_playing()
            and self.audio.current_prayer in clean_prayers
        ):
            self.stop_alarm_audio()
        self._refresh_event_controls()
        for pid in PRAYER_NAME:
            self._refresh_toggle(pid)
            self._refresh_tarhim_cell(pid)
        if clean_prayers:
            w_txt = (
                "Semua Waktu"
                if len(clean_prayers) >= len(PRAYER_NAME)
                else ", ".join(prayer_display_name(p, target_date) for p in clean_prayers)
            )
            self._status(f"🔕 Jadwal acara disimpan: {format_short_date(target_date)} ({w_txt} dimatikan)", GOLD)
        else:
            self._status(f"✅ Alarm pada {format_short_date(target_date)} kembali normal", EMERALD)

    def _style_evt_seg(self, seg: tk.Frame, cap: tk.Label, btn: tk.Button,
                       bg: str, border: str, fg: str, text: str) -> None:
        self._set(seg, bg=bg, highlightbackground=border)
        self._set(cap, bg=bg)
        self._set(btn, text=text, bg=bg, fg=fg, activebackground=bg)

    def _refresh_event_controls(self) -> None:
        d = self.selected_event_date
        d_str = d.strftime("%Y-%m-%d")
        ms = self.config.get("mute_schedule", {})
        prayers = (ms.get(d_str) or {}).get("prayers", [])

        self._style_evt_seg(
            self.seg_evt_date, self.lbl_evt_date_cap, self.btn_evt_date,
            bg=AMBER_BG if prayers else BG_ROW,
            border="#F59E0B" if prayers else BG_ROW,
            fg=AMBER_FG if prayers else TEXT,
            text=f"📅 {format_short_date(d)} ▾",
        )

        if not prayers:
            p_txt, p_bg, p_bd, p_fg = "Semua Aktif ▾", BG_ROW, BG_ROW, TEXT
        elif len(prayers) >= len(PRAYER_NAME):
            p_txt, p_bg, p_bd, p_fg = "🔕 Seharian ▾", AMBER_BG, "#F59E0B", AMBER_FG
        elif len(prayers) == 1:
            p_txt, p_bg, p_bd, p_fg = f"🔕 {prayer_display_name(prayers[0], d)} ▾", AMBER_BG, "#F59E0B", AMBER_FG
        else:
            p_txt, p_bg, p_bd, p_fg = f"🔕 {len(prayers)} Waktu ▾", AMBER_BG, "#F59E0B", AMBER_FG
        self._style_evt_seg(self.seg_evt_prayers, self.lbl_evt_prayers_cap, self.btn_evt_prayers, p_bg, p_bd, p_fg, p_txt)

        active_dates = [k for k, v in ms.items() if v.get("prayers")]
        today_str = self._today_date().strftime("%Y-%m-%d")
        today_muted = bool((ms.get(today_str) or {}).get("prayers"))
        if today_muted:
            l_txt, l_bg, l_bd, l_fg = f"🔇 Hari Ini ({len(active_dates)})", AMBER_BG, "#F59E0B", AMBER_FG
        elif active_dates:
            l_txt, l_bg, l_bd, l_fg = f"📋 {len(active_dates)} Terjadwal", BLUE_BG, BLUE, "#DBEAFE"
        else:
            l_txt, l_bg, l_bd, l_fg = "📋 0 Acara", BG_ROW, BG_ROW, TEXT
        self._style_evt_seg(self.seg_evt_list, self.lbl_evt_list_cap, self.btn_evt_list, l_bg, l_bd, l_fg, l_txt)

    def _open_calendar_dialog(self) -> None:
        muted_dates = {k for k, v in self.config.get("mute_schedule", {}).items() if v.get("prayers")}
        CalendarPickerDialog(
            parent=self.root,
            selected_date=self.selected_event_date,
            today_date=self._today_date(),
            muted_dates=muted_dates,
            on_select=self._on_event_date_selected,
            scale=self.s,
            icon_path=str(self.icon_path),
        )

    def _on_event_date_selected(self, d: dt.date) -> None:
        self.selected_event_date = d
        self._refresh_event_controls()
        self._open_mute_dialog()

    def _open_mute_dialog(self) -> None:
        d = self.selected_event_date
        d_str = d.strftime("%Y-%m-%d")
        entry = self.config.get("mute_schedule", {}).get(d_str, {})
        MutePrayerDialog(
            parent=self.root,
            target_date=d,
            prayer_items=PRAYER_ITEMS,
            current_prayers=list(entry.get("prayers", [])),
            current_note=str(entry.get("note", "")),
            on_save=self.set_mute_for_date,
            scale=self.s,
            icon_path=str(self.icon_path),
        )

    def _open_event_list_dialog(self) -> None:
        EventListDialog(
            parent=self.root,
            today_date=self._today_date(),
            mute_schedule=self.config.get("mute_schedule", {}),
            prayer_names=PRAYER_NAME,
            all_prayer_ids=list(PRAYER_NAME.keys()),
            on_toggle_today_silent=self._toggle_today_silent_quick,
            on_edit_date=self._on_event_date_selected,
            on_delete_date=self._delete_mute_date_str,
            scale=self.s,
            icon_path=str(self.icon_path),
        )

    def _toggle_today_silent_quick(self) -> None:
        today = self._today_date()
        d_str = today.strftime("%Y-%m-%d")
        cur = (self.config.get("mute_schedule", {}).get(d_str) or {}).get("prayers", [])
        self.selected_event_date = today
        if len(cur) >= len(PRAYER_NAME):
            self.set_mute_for_date(today, [], "")
        else:
            self.set_mute_for_date(today, list(PRAYER_NAME.keys()), "Senyap hari ini")

    def _delete_mute_date_str(self, d_str: str) -> None:
        try:
            d_obj = dt.date.fromisoformat(d_str)
        except ValueError:
            self.config.get("mute_schedule", {}).pop(d_str, None)
            save_config(self.config)
            self._refresh_event_controls()
            return
        self.set_mute_for_date(d_obj, [], "")

    # ------------------------------------------------------------------ pengaturan baris & startup
    def _toggle_alarm(self, pid: str) -> None:
        today = self.loaded_date or self._today_date()
        if self.is_prayer_muted_on(today.strftime("%Y-%m-%d"), pid):
            self.selected_event_date = today
            self._open_mute_dialog()
            return
        eff_cfg = self._effective_cfg(pid, today)
        eff_cfg["enabled"] = not bool(eff_cfg.get("enabled", True))
        save_config(self.config)
        if (
            not eff_cfg["enabled"]
            and self.audio.is_playing()
            and self.audio.current_kind == "tarhim"
            and self.audio.current_prayer == pid
        ):
            self.stop_alarm_audio()
        self._refresh_jumat_toolbar()
        self._refresh_toggle(pid)
        self._refresh_tarhim_cell(pid)

    def _refresh_toggle(self, pid: str) -> None:
        today_d = self.loaded_date or self._today_date()
        on = bool(self._effective_cfg(pid, today_d).get("enabled", True))
        muted_today = self.is_prayer_muted_on(today_d.strftime("%Y-%m-%d"), pid)
        if muted_today and on:
            self._set(self.rows[pid]["btn_toggle"],
                      text="🔇 ACARA", bg=AMBER_BG, fg=AMBER_FG, activebackground="#784212")
            return
        self._set(self.rows[pid]["btn_toggle"],
                  text="●  AKTIF" if on else "○  MATI",
                  bg=GREEN_BG if on else BG_PILL,
                  fg="#86EFAC" if on else TEXT_2,
                  activebackground=IOS_GREEN if on else BORDER_HI)

    def _refresh_sound_display(self, pid: str) -> None:
        today_d = self.loaded_date or self._today_date()
        p_cfg = self._effective_cfg(pid, today_d)
        label = p_cfg.get("sound_label", PRAYER_DEFAULT_SOUND[pid])
        if label == CUSTOM_AUDIO_LABEL and p_cfg.get("custom_file"):
            self.rows[pid]["sound_var"].set("📁 " + pathlib.Path(p_cfg["custom_file"]).name)
        elif label == CUSTOM_TARHIM_ADZAN_LABEL and p_cfg.get("custom_tarhim_file"):
            adzan_tag = "Adzan Subuh" if pid == "subuh" else "Adzan Umum"
            self.rows[pid]["sound_var"].set(f"📁 {pathlib.Path(p_cfg['custom_tarhim_file']).name} → {adzan_tag}")
        else:
            self.rows[pid]["sound_var"].set(label)
        self._refresh_tarhim_cell(pid)

    def _on_sound_selected(self, pid: str) -> None:
        today_d = self.loaded_date or self._today_date()
        chosen = self.rows[pid]["sound_var"].get()
        if chosen == CUSTOM_AUDIO_LABEL:
            self._browse_custom_audio(pid, is_tarhim=False)
            return
        if chosen == CUSTOM_TARHIM_ADZAN_LABEL:
            self._browse_custom_audio(pid, is_tarhim=True)
            return
        self._effective_cfg(pid, today_d)["sound_label"] = chosen
        save_config(self.config)
        self._refresh_jumat_toolbar()
        self._refresh_sound_display(pid)

    def _browse_custom_audio(self, pid: str, is_tarhim: bool = False) -> None:
        today_d = self.loaded_date or self._today_date()
        d_name = prayer_display_name(pid, today_d)
        title = (
            f"Pilih file Tarhim/Syiir MP3 sebelum Adzan {d_name}"
            if is_tarhim
            else f"Pilih file suara untuk {d_name}"
        )
        path = filedialog.askopenfilename(
            parent=self.root,
            title=title,
            filetypes=[("File Audio", "*.mp3 *.wav *.m4a *.ogg *.wma"), ("Semua File", "*.*")],
        )
        if path:
            eff_cfg = self._effective_cfg(pid, today_d)
            if is_tarhim:
                eff_cfg["sound_label"] = CUSTOM_TARHIM_ADZAN_LABEL
                eff_cfg["custom_tarhim_file"] = path
            else:
                eff_cfg["sound_label"] = CUSTOM_AUDIO_LABEL
                eff_cfg["custom_file"] = path
            save_config(self.config)
        self._refresh_jumat_toolbar()
        self._refresh_sound_display(pid)

    def _on_volume_change(self, _v: str) -> None:
        v = int(round(float(self.vol_var.get())))
        self._set(self.lbl_vol_pct, text=f"{v}%")
        self.audio.set_volume(v)
        self.config["volume"] = v
        save_config(self.config)

    def _on_startup_toggled(self) -> None:
        want = bool(self.startup_var.get())
        ok = set_startup_enabled(want, pathlib.Path(__file__).resolve())
        if ok:
            self.config["auto_start"] = want
            save_config(self.config)
            self._status(
                "✅ Autostart aktif — aplikasi otomatis menyala setiap Windows hidup"
                if want
                else "Autostart Windows dimatikan",
                EMERALD if want else TEXT_2,
            )
        else:
            self.startup_var.set(not want)

    # ------------------------------------------------------------------ audio, equalizer & uji
    def _status(self, text: str, color: str = TEXT_2) -> None:
        self._set(self.lbl_status, text=text, fg=color)

    def _on_viz_pill_click(self) -> None:
        if self.audio.is_playing():
            self.stop_alarm_audio()
        else:
            self._status("🔊 Audio SIAGA — equalizer menyala otomatis saat Tarhim, Adzan, atau Uji diputar.", EMERALD)

    def _update_audio_visualizer(self, playing: bool) -> None:
        if playing:
            kind = getattr(self.audio, "current_kind", "")
            pid = getattr(self.audio, "current_prayer", "")
            if kind == "tarhim":
                lbl_txt = "TARHIM AKTIF"
            elif kind == "alarm":
                lbl_txt = "IMSAK AKTIF" if pid == "imsak" else "ADZAN AKTIF"
            else:
                lbl_txt = "AUDIO AKTIF"
            bg_v = "#102D2C"
            self._set(self.viz_frame, bg=bg_v, highlightbackground=EMERALD)
            self._set(self.viz_canvas, bg=bg_v)
            self._set(self.lbl_viz, text=lbl_txt, bg=bg_v, fg="#A7F3D0")

            self._viz_phase += 0.62
            bar_w = max(3, self.px(3))
            gap = max(2, self.px(3))
            max_h = max(6, self._viz_h - 1)
            for i, bar_id in enumerate(self._viz_bars):
                wave = 0.25 + 0.75 * abs(math.sin(self._viz_phase + i * 0.75))
                bh = max(self.px(3), int(round(wave * max_h)))
                x0 = self.px(1) + i * (bar_w + gap)
                self.viz_canvas.coords(bar_id, x0, self._viz_h - bh, x0 + bar_w, self._viz_h)
                self.viz_canvas.itemconfigure(bar_id, fill=VIZ_COLORS[i % len(VIZ_COLORS)])
        else:
            self._set(self.viz_frame, bg=BG_PILL, highlightbackground=BORDER_HI)
            self._set(self.viz_canvas, bg=BG_PILL)
            self._set(self.lbl_viz, text="SIAGA", bg=BG_PILL, fg=TEXT_2)
            bar_w = max(3, self.px(3))
            gap = max(2, self.px(3))
            rest_heights = (4, 7, 5, 8, 6, 7, 4)
            for i, bar_id in enumerate(self._viz_bars):
                bh = self.px(rest_heights[i])
                x0 = self.px(1) + i * (bar_w + gap)
                self.viz_canvas.coords(bar_id, x0, self._viz_h - bh, x0 + bar_w, self._viz_h)
                self.viz_canvas.itemconfigure(bar_id, fill=VIZ_IDLE_COLOR)

        cur_pid = getattr(self.audio, "current_prayer", "") if playing else ""
        for pid, row in self.rows.items():
            active_here = playing and cur_pid == pid
            self._set(
                row["btn_test"],
                text="■ Stop" if active_here else "▶ Uji",
                bg=RED if active_here else BG_PILL,
                fg="#FFFFFF" if active_here else TEXT,
            )

    def _test_prayer_sound(self, pid: str) -> None:
        if self.audio.is_playing() and self.audio.current_prayer == pid:
            self.stop_alarm_audio()
            return
        today_d = self.loaded_date or self._today_date()
        d_name = prayer_display_name(pid, today_d)
        tarhim_path = self._row_tarhim_path(pid, today_d)
        adzan_path = self._row_adzan_path(pid, today_d)
        path = tarhim_path if tarhim_path is not None else adzan_path
        if path is None:
            messagebox.showwarning("Suara Tidak Tersedia", f"Tidak ada file suara untuk {d_name}.")
            return
        if self.audio.play(path, volume_pct=self.vol_var.get(), label=f"Uji {d_name}", kind="test", prayer_id=pid):
            if tarhim_path is not None and adzan_path is not None:
                self._status(
                    f"🔊 Uji Tarhim {d_name} ({path.name}) — saat jadwal asli otomatis sambung ke {adzan_path.name}",
                    TEAL,
                )
            else:
                self._status(f"🔊 Memutar uji suara {d_name} — {path.name}", BLUE_SOFT)
        else:
            messagebox.showwarning("File Audio Tidak Ditemukan",
                                   f"File suara untuk {d_name} tidak bisa diputar:\n{path}")

    def stop_alarm_audio(self) -> None:
        self.audio.stop()
        self._active_tarhim_stop_dt = None
        self._active_tarhim_prayer = ""
        self._status(IDLE_STATUS)
        self._update_audio_visualizer(False)
        if self.active_popup and self.active_popup.winfo_exists():
            self.active_popup.destroy()
        self.active_popup = None

    # ------------------------------------------------------------------ detak jam & penjadwal
    def _tick(self) -> None:
        self._drain_queues()
        if not self.root.winfo_exists():
            return

        utc = int(self.current_city.get("utc_offset", 7))
        now = get_city_now(utc, use_system_clock=False)

        self._set(self.lbl_clock, text=now.strftime("%H:%M:%S"))

        if self.loaded_date is not None and now.date() != self.loaded_date:
            self.loaded_date = now.date()
            self._cleanup_past_mute_dates(now.date())
            if self.selected_event_date < now.date():
                self.selected_event_date = now.date()
            self._refresh_event_controls()
            self._refresh_all_rows_meta()
            self.refresh_schedule_async(force_online=False)

        if (
            self.config.get("auto_location", True)
            and self._last_auto_detect_ts > 0
            and (time.monotonic() - self._last_auto_detect_ts) >= AUTO_REDETECT_SECONDS
        ):
            self.detect_location_async(silent=True)

        if self.today_schedule:
            self._update_next_prayer_and_check_alarm(now)

        playing = self.audio.is_playing()
        if playing:
            self._update_audio_visualizer(True)
        if playing != self._was_playing:
            self._was_playing = playing
            self._set(self.btn_stop, bg=RED if playing else RED_BG, fg="#FFFFFF" if playing else "#FCA5A5")
            if not playing:
                self._active_tarhim_stop_dt = None
                self._active_tarhim_prayer = ""
                self._update_audio_visualizer(False)
                self._status(IDLE_STATUS)

        self.root.after(140 if playing else 250, self._tick)

    def _update_next_prayer_and_check_alarm(self, now: dt.datetime) -> None:
        today_d = now.date()
        now_hhmm = now.strftime("%H:%M")
        date_str = now.strftime("%Y-%m-%d")
        city_id = f"{self.current_city['provinsi']}|{self.current_city['kabkota']}"

        # 1. PRIORITAS UTAMA: Hentikan Tarhim OTOMATIS tepat saat waktu Adzan tiba
        if (
            self.audio.is_playing()
            and self.audio.current_kind == "tarhim"
            and self._active_tarhim_stop_dt is not None
            and now >= self._active_tarhim_stop_dt
        ):
            ended_prayer = prayer_display_name(self._active_tarhim_prayer, today_d)
            self.audio.stop()
            self._active_tarhim_stop_dt = None
            self._active_tarhim_prayer = ""
            self._status(f"⏹ Tarhim otomatis berhenti — Waktu {ended_prayer} tiba", TEXT_2)

        # 2. Pemicu Adzan / Imsak tepat pada jam jadwal
        for pid, _pname, icon, _ in PRAYER_ITEMS:
            hhmm = self.today_schedule.get(pid, "")
            if not hhmm or ":" not in hhmm:
                continue
            if now_hhmm == hhmm:
                if pid in TARHIM_PRAYERS:
                    self.triggered_tarhim_keys.add(f"{city_id}|{date_str}|tarhim|{pid}|{hhmm}")
                eff_cfg = self._effective_cfg(pid, today_d)
                if not eff_cfg.get("enabled", True):
                    continue
                if self.is_prayer_muted_on(date_str, pid):
                    continue
                adzan_path = self._row_adzan_path(pid, today_d)
                if adzan_path is None:
                    continue
                key = f"{city_id}|{date_str}|{pid}|{hhmm}"
                if key not in self.triggered_keys:
                    self.triggered_keys.add(key)
                    is_jumat = is_jumat_slot(pid, today_d)
                    d_name = prayer_display_name(pid, today_d)
                    d_icon = "🕌" if is_jumat else icon
                    self._trigger_alarm(pid, d_name, d_icon, hhmm, adzan_path, is_jumat=is_jumat)

        # 3. Pemicu Tarhim pra-Adzan otomatis: Subuh (-60m 1x), Jumat khusus, lainnya (-30m)
        for pid in TARHIM_PRAYERS:
            eff_cfg = self._effective_cfg(pid, today_d)
            if not eff_cfg.get("enabled", True):
                continue
            if self.is_prayer_muted_on(date_str, pid):
                continue
            tarhim_path = self._row_tarhim_path(pid, today_d)
            if tarhim_path is None:
                continue
            adzan_hhmm = self.today_schedule.get(pid, "")
            parts = adzan_hhmm.split(":")
            if len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
                continue
            tkey = f"{city_id}|{date_str}|tarhim|{pid}|{adzan_hhmm}"
            if tkey in self.triggered_tarhim_keys:
                continue

            adzan_dt = now.replace(hour=int(parts[0]), minute=int(parts[1]), second=0, microsecond=0)
            lead_min = tarhim_lead_minutes(pid, today_d, self.config)
            tarhim_start_dt = adzan_dt - dt.timedelta(minutes=lead_min)

            if tarhim_start_dt <= now < adzan_dt:
                if self.audio.is_playing() and self.audio.current_kind == "alarm":
                    continue
                elapsed = (now - tarhim_start_dt).total_seconds()
                dur = get_audio_duration(tarhim_path)
                if elapsed > 60.0 and dur is not None and elapsed >= dur - 5.0:
                    self.triggered_tarhim_keys.add(tkey)
                    continue
                start_sec = 0.0 if elapsed <= 60.0 else elapsed
                self.triggered_tarhim_keys.add(tkey)
                self._start_tarhim(pid, adzan_hhmm, adzan_dt, tarhim_path, start_sec=start_sec, target_date=today_d)
                break

        # 4. Hitung waktu berikutnya & sorot baris aktif (Liquid Blue)
        next_pid, next_name, target = None, "", None
        for pid, _pname, _, _ in PRAYER_ITEMS:
            hhmm = self.today_schedule.get(pid, "")
            parts = hhmm.split(":")
            if len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
                continue
            cand = now.replace(hour=int(parts[0]), minute=int(parts[1]), second=0, microsecond=0)
            if cand > now:
                next_pid = pid
                next_name = prayer_display_name(pid, today_d)
                target = cand
                break
        if target is None:
            imsak = self.tomorrow_schedule.get("imsak") or self.today_schedule.get("imsak", "04:15")
            hh, mm = (int(x) for x in imsak.split(":"))
            t = now.date() + dt.timedelta(days=1)
            next_pid, next_name = "imsak", "Imsak (besok)"
            target = dt.datetime(t.year, t.month, t.day, hh, mm, tzinfo=now.tzinfo)

        sec = max(0, int((target - now).total_seconds()))
        self._set(self.lbl_next_title, text=f"MENUJU {next_name.upper()}")
        self._set(self.lbl_countdown, text=f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}")

        if next_pid != self._last_next_pid:
            self._last_next_pid = next_pid
            for pid in PRAYER_NAME:
                row = self.rows[pid]
                is_next = pid == next_pid
                is_fri_custom = is_jumat_slot(pid, today_d) and self.config["jumat"].get("use_custom", True)
                bg = BG_ROW_NEXT if is_next else BG_ROW
                self._set(row["bg"], bg=bg, highlightbackground=BLUE if is_next else BORDER)
                for k in ("lbl_icon", "name_wrap", "lbl_name", "lbl_tarhim", "lbl_time"):
                    self._set(row[k], bg=bg)
                self._set(row["lbl_name"], fg="#FFFFFF" if is_next else TEXT)
                self._set(row["lbl_icon"], fg=BLUE_SOFT if is_next else "#CBD5E1")

                badge = row["lbl_badge"]
                if is_next:
                    self._set(badge, text="Selanjutnya", bg=BLUE, fg="#FFFFFF")
                    if not row["badge_shown"]:
                        badge.pack(side="left", padx=(self.px(6), 0))
                        row["badge_shown"] = True
                elif is_fri_custom:
                    self._set(badge, text="Khusus", bg=GREEN_BG, fg="#86EFAC")
                    if not row["badge_shown"]:
                        badge.pack(side="left", padx=(self.px(6), 0))
                        row["badge_shown"] = True
                elif row["badge_shown"]:
                    badge.pack_forget()
                    row["badge_shown"] = False

    def _start_tarhim(
        self,
        pid: str,
        adzan_hhmm: str,
        adzan_dt: dt.datetime,
        tarhim_path: pathlib.Path,
        start_sec: float = 0.0,
        target_date: dt.date | None = None,
    ) -> None:
        pname = prayer_display_name(pid, target_date)
        ok = self.audio.play(
            tarhim_path,
            volume_pct=self.vol_var.get(),
            label=f"Tarhim Pra-{pname}",
            kind="tarhim",
            prayer_id=pid,
            start_sec=start_sec,
        )
        if ok:
            self._active_tarhim_stop_dt = adzan_dt
            self._active_tarhim_prayer = pid
            self._was_playing = False
            lanjut = " lalu sambung Adzan" if self._row_adzan_path(pid, target_date) is not None else ""
            self._status(
                f"🎵 Tarhim Pra-{pname} menyala — otomatis berhenti jam {adzan_hhmm}{lanjut}",
                TEAL,
            )

    def _trigger_alarm(
        self,
        pid: str,
        pname: str,
        icon: str,
        hhmm: str,
        audio_path: pathlib.Path,
        is_jumat: bool = False,
    ) -> None:
        self._active_tarhim_stop_dt = None
        self._active_tarhim_prayer = ""
        self.audio.play(
            audio_path,
            volume_pct=self.vol_var.get(),
            label=f"Alarm {pname}",
            kind="alarm",
            prayer_id=pid,
        )
        self._was_playing = False
        self._status(f"🔔 ALARM {pname.upper()} BERBUNYI ({hhmm})", GOLD)
        self._show_alarm_popup(pid, pname, icon, hhmm, is_jumat=is_jumat)

    def _show_alarm_popup(self, pid: str, pname: str, icon: str, hhmm: str, is_jumat: bool = False) -> None:
        if self.active_popup and self.active_popup.winfo_exists():
            self.active_popup.destroy()
        P = self.px
        pop = tk.Toplevel(self.root)
        pop.title(f"Waktu {pname} — {self.current_city['kabkota']}")
        pop.configure(bg=BG_MAIN)
        pop.resizable(False, False)
        pop.attributes("-topmost", True)
        try:
            pop.iconbitmap(str(self.icon_path))
        except Exception:
            pass
        self.active_popup = pop

        box = tk.Frame(pop, bg=BG_CARD, highlightbackground=BLUE, highlightthickness=2,
                       padx=P(28), pady=P(22))
        box.pack(fill="both", expand=True, padx=P(8), pady=P(8))
        if pid == "imsak":
            title = f"{icon}  PERINGATAN WAKTU IMSAK"
        elif is_jumat:
            title = f"{icon}  WAKTU SHOLAT JUMAT TELAH TIBA"
        else:
            title = f"{icon}  WAKTU {pname.upper()} TELAH TIBA"
        tk.Label(box, text=title, font=(FONT, 15, "bold"), fg="#FFFFFF", bg=BG_CARD).pack(pady=(0, P(6)))
        c = self.current_city
        tk.Label(box, text=f"{c['kabkota']}, {c['provinsi']}  •  {hhmm} {c['zona']}",
                 font=(FONT, 11, "bold"), fg=BLUE_SOFT, bg=BG_CARD).pack(pady=(0, P(12)))
        if is_jumat:
            msg = "Waktu Sholat Jumat telah masuk.\nSegera bergegas menuju masjid dan perbanyak shalawat."
        else:
            msg = {
                "imsak": "Sebentar lagi masuk waktu Subuh.\nSegera selesaikan sahur dan bersiap beribadah.",
                "subuh": "Ash-shalaatu khairum minan-nauum.\nSelamat menunaikan Sholat Subuh.",
                "maghrib": "Selamat berbuka puasa & menunaikan Sholat Maghrib.\n"
                           "“Dzahabazh zhama’u wabtallatil ‘uruuqu wa tsabatal ajru insyaa Allah.”",
            }.get(pid, f"Selamat menunaikan Sholat {pname} tepat pada waktunya.")
        tk.Label(box, text=msg, font=(FONT, 10), fg=TEXT_2, bg=BG_CARD, justify="center",
                 wraplength=P(420)).pack(pady=(0, P(18)))
        self._button(box, "⏹   MATIKAN SUARA ALARM", self.stop_alarm_audio, RED, "#FFFFFF",
                     "#DC2626", size=11).pack(ipadx=P(10), ipady=P(4))
        pop.protocol("WM_DELETE_WINDOW", self.stop_alarm_audio)

        pop.update_idletasks()
        pw, ph = pop.winfo_reqwidth(), pop.winfo_reqheight()
        pop.geometry(f"+{(pop.winfo_screenwidth() - pw) // 2}+{(pop.winfo_screenheight() - ph) // 3}")

    # ------------------------------------------------------------------ jendela & tray lifecycle
    def _show_window(self) -> None:
        self.root.deiconify()
        self.root.state("normal")
        self.root.lift()
        self.root.focus_force()

    def _on_window_close(self) -> None:
        if self.tray is not None:
            self.root.withdraw()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                self.tray.show_balloon(
                    "Alarm Adzan & Tarhim Tetap Aktif",
                    "Aplikasi berjalan otomatis di belakang layar. Klik ikon bulan sabit di pojok kanan bawah untuk membuka.",
                )
        else:
            self._quit_app()

    def _quit_app(self) -> None:
        self.audio.stop()
        save_config(self.config)
        if self.tray is not None:
            self.tray.stop()
            self.tray = None
        if self.root.winfo_exists():
            self.root.destroy()


def run_self_test() -> int:
    from jadwal_service import match_city_from_location

    print("=== Uji Otomatis Alarm Adzan Indonesia (Liquid Glass + Adzan Jumat) ===")
    cities = load_cities()
    assert len(cities) >= 500
    print(f"[OK] {len(cities)} kab/kota termuat")

    # Uji logika Hari Jumat
    fri = dt.date(2026, 12, 4)
    sat = dt.date(2026, 12, 5)
    assert is_friday_date(fri) and not is_friday_date(sat)
    assert prayer_display_name("dzuhur", fri) == "Jumat"
    assert prayer_display_name("dzuhur", sat) == "Dzuhur"
    cfg_test = default_config()
    cfg_test["jumat"]["lead_min"] = 45
    assert tarhim_lead_minutes("dzuhur", fri, cfg_test) == 45
    assert tarhim_lead_minutes("dzuhur", sat, cfg_test) == 30
    assert tarhim_lead_minutes("subuh", fri, cfg_test) == 60
    print("[OK] Logika Adzan Jumat & durasi Tarhim khusus Jumat terverifikasi")

    cases = [
        ("Mojokerto", "East Java", "Mojokerto"),
        ("Surabaya", "East Java", "Surabaya"),
        ("Bandung", "West Java", "Bandung"),
        ("Makassar", "South Sulawesi", "Makassar"),
        ("Jayapura", "Papua", "Jayapura"),
        ("Kecamatan Tidak Dikenal", "Central Java", "Semarang"),
    ]
    for raw_c, raw_r, expect in cases:
        m = match_city_from_location(cities, raw_c, raw_r)
        assert m is not None and expect.lower() in m["kabkota"].lower(), (raw_c, raw_r, m)
        print(f"[OK] Lokasi otomatis '{raw_c}, {raw_r}' -> {m['kabkota']}, {m['provinsi']} ({m['zona']})")

    icon_p = ICON_FILE if ICON_FILE.exists() else ensure_app_icon(DATA_DIR / "app_icon.ico")
    assert icon_p.exists() and icon_p.stat().st_size > 1000
    print(f"[OK] Ikon aplikasi tersedia: {icon_p.name} ({icon_p.stat().st_size} byte)")

    root = tk.Tk()
    app = AlarmAdzanApp(root, start_hidden=False, enable_tray=True, sync_startup_registry=False)
    for _ in range(8):
        root.update()
    root.update_idletasks()
    print(f"[OK] UI Liquid Glass + Equalizer + System Tray: {root.winfo_width()}x{root.winfo_height()}, tray_aktif={bool(app.tray and app.tray._hwnd)}")
    ok_wav = app.audio.play(SOUNDS_DIR / "imsak_sirine.wav", volume_pct=10, kind="test", prayer_id="imsak")
    app._update_audio_visualizer(True)
    root.update()
    app.stop_alarm_audio()
    ok_mp3 = app.audio.play(SOUNDS_DIR / TARHIM_DEFAULT_FILE, volume_pct=10, kind="test", prayer_id="dzuhur")
    app._update_audio_visualizer(True)
    root.update()
    app.stop_alarm_audio()
    print(f"[OK] Tes putar audio & equalizer: WAV={ok_wav}, MP3={ok_mp3}")
    app._quit_app()
    print("=== Semua pengujian berhasil ===")
    return 0


def main() -> None:
    if "--self-test" in sys.argv:
        raise SystemExit(run_self_test())

    guard = SingleInstanceGuard()
    if guard.already_running:
        guard.notify_existing_to_show()
        guard.release()
        return

    root = tk.Tk()
    start_hidden = "--tray" in sys.argv or "--minimized" in sys.argv
    app = AlarmAdzanApp(root, start_hidden=start_hidden, enable_tray=True, sync_startup_registry=True)
    guard.start_listener(lambda: app._cmd_queue.put("show"))
    try:
        root.mainloop()
    finally:
        guard.release()


if __name__ == "__main__":
    main()
