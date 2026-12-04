"""
Komponen Popup Kalender, Penjadwalan Matikan Alarm (Acara), & Pengaturan Khusus Jumat
untuk Alarm Adzan Indonesia — tema Apple Liquid Glass Midnight (100% Tkinter murni).
"""

from __future__ import annotations

import calendar
import datetime as dt
import pathlib
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from jadwal_service import BULAN_INDONESIA, format_tanggal_indo

BG_MAIN = "#090C10"
BG_CARD = "#111824"
BG_ROW = "#162030"
BG_INPUT = "#0D1420"
BORDER = "#243247"
BORDER_HI = "#334766"
BLUE = "#3B82F6"
BLUE_SOFT = "#60A5FA"
BLUE_BG = "#192F52"
IOS_GREEN = "#30D158"
EMERALD = "#34D399"
GOLD = "#FBBF24"
AMBER = "#F59E0B"
AMBER_BG = "#3D2B12"
AMBER_FG = "#FDE68A"
RED = "#FF453A"
RED_BG = "#3B181C"
TEXT = "#F8FAFC"
TEXT_2 = "#94A3B8"
TEXT_3 = "#64748B"

FONT = "Segoe UI"
MONO = "Consolas"

BULAN_SINGKAT = [
    "", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
    "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
]
HARI_SINGKAT = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]


def format_short_date(d: dt.date) -> str:
    return f"{d.day:02d} {BULAN_SINGKAT[d.month]} {d.year}"


def _place_centered(win: tk.Toplevel, parent: tk.Misc) -> None:
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    px = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
    py = parent.winfo_rooty() + (parent.winfo_height() - h) // 3
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    px = max(16, min(sw - w - 16, px))
    py = max(16, min(sh - h - 48, py))
    win.geometry(f"+{px}+{py}")


class CalendarPickerDialog(tk.Toplevel):
    """Popup Kalender Bulanan interaktif (Tanggal, Bulan, Tahun)."""

    def __init__(
        self,
        parent: tk.Misc,
        selected_date: dt.date,
        today_date: dt.date,
        muted_dates: set[str],
        on_select: Callable[[dt.date], None],
        scale: float = 1.0,
        icon_path: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.title("Pilih Tanggal Acara")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        if icon_path:
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

        self._s = scale
        self._selected = selected_date
        self._today = today_date
        self._muted_dates = muted_dates
        self._on_select = on_select
        self._view_year = selected_date.year
        self._view_month = selected_date.month

        self._build()
        self._render_month()
        _place_centered(self, parent)

    def _px(self, v: float) -> int:
        return int(round(v * self._s))

    def _build(self) -> None:
        P = self._px
        box = tk.Frame(self, bg=BG_CARD, highlightbackground=BORDER_HI, highlightthickness=1, padx=P(14), pady=P(12))
        box.pack(fill="both", expand=True, padx=P(8), pady=P(8))

        nav = tk.Frame(box, bg=BG_CARD)
        nav.pack(fill="x", pady=(0, P(8)))

        def nav_btn(txt: str, cmd: Callable[[], None]) -> tk.Button:
            return tk.Button(
                nav, text=txt, command=cmd, bg=BG_ROW, fg=TEXT,
                activebackground=BORDER_HI, activeforeground="#FFFFFF",
                relief="flat", bd=0, font=(FONT, 9, "bold"),
                padx=P(8), pady=P(3), cursor="hand2",
            )

        nav_btn("«", lambda: self._shift_year(-1)).pack(side="left")
        nav_btn("‹", lambda: self._shift_month(-1)).pack(side="left", padx=(P(4), 0))
        self.lbl_ym = tk.Label(nav, text="", font=(FONT, 11, "bold"), fg=TEXT, bg=BG_CARD, width=16)
        self.lbl_ym.pack(side="left", expand=True, fill="x")
        nav_btn("»", lambda: self._shift_year(1)).pack(side="right")
        nav_btn("›", lambda: self._shift_month(1)).pack(side="right", padx=(0, P(4)))

        self.grid_frame = tk.Frame(box, bg=BG_CARD)
        self.grid_frame.pack()

        foot = tk.Frame(box, bg=BG_CARD)
        foot.pack(fill="x", pady=(P(10), 0))
        tk.Label(
            foot, text="● Oranye = ada waktu dimatikan", font=(FONT, 8),
            fg=AMBER_FG, bg=BG_CARD,
        ).pack(side="left")
        tk.Button(
            foot, text="Hari Ini", command=lambda: self._pick(self._today),
            bg=BLUE_BG, fg="#DBEAFE", activebackground=BLUE, activeforeground="#FFFFFF",
            relief="flat", bd=0, font=(FONT, 9, "bold"), padx=P(10), pady=P(3), cursor="hand2",
        ).pack(side="right")

    def _shift_month(self, delta: int) -> None:
        m = self._view_month + delta
        if m < 1:
            self._view_month = 12
            self._view_year -= 1
        elif m > 12:
            self._view_month = 1
            self._view_year += 1
        else:
            self._view_month = m
        self._render_month()

    def _shift_year(self, delta: int) -> None:
        self._view_year = max(2024, min(2040, self._view_year + delta))
        self._render_month()

    def _render_month(self) -> None:
        P = self._px
        self.lbl_ym.config(text=f"{BULAN_INDONESIA[self._view_month]} {self._view_year}")
        for w in self.grid_frame.winfo_children():
            w.destroy()

        for c, h in enumerate(HARI_SINGKAT):
            tk.Label(
                self.grid_frame, text=h, font=(FONT, 8, "bold"),
                fg=BLUE_SOFT if c == 6 else TEXT_3, bg=BG_CARD, width=4,
            ).grid(row=0, column=c, pady=(0, P(4)))

        cal = calendar.Calendar(firstweekday=0)
        weeks = cal.monthdatescalendar(self._view_year, self._view_month)
        for r, week in enumerate(weeks, start=1):
            for c, d in enumerate(week):
                in_month = d.month == self._view_month
                d_str = d.strftime("%Y-%m-%d")
                is_muted = d_str in self._muted_dates
                is_sel = d == self._selected
                is_today = d == self._today

                if is_sel:
                    bg, fg = BLUE, "#FFFFFF"
                elif is_muted:
                    bg, fg = AMBER_BG, AMBER_FG
                elif is_today:
                    bg, fg = "#133327", "#86EFAC"
                else:
                    bg = BG_ROW if in_month else BG_CARD
                    fg = TEXT if in_month else TEXT_3

                label = f"{d.day}•" if is_muted and not is_sel else str(d.day)
                btn = tk.Button(
                    self.grid_frame, text=label, width=4, pady=P(4),
                    bg=bg, fg=fg, activebackground=BORDER_HI, activeforeground="#FFFFFF",
                    relief="flat", bd=0, font=(FONT, 9, "bold" if (is_sel or is_muted or is_today) else "normal"),
                    cursor="hand2", command=lambda chosen=d: self._pick(chosen),
                )
                btn.grid(row=r, column=c, padx=P(2), pady=P(2))

    def _pick(self, d: dt.date) -> None:
        self._on_select(d)
        self.destroy()


class MutePrayerDialog(tk.Toplevel):
    """Popup memilih waktu sholat apa saja yang dimatikan pada tanggal tertentu."""

    def __init__(
        self,
        parent: tk.Misc,
        target_date: dt.date,
        prayer_items: list[tuple[str, str, str, str]],
        current_prayers: list[str],
        current_note: str,
        on_save: Callable[[dt.date, list[str], str], None],
        scale: float = 1.0,
        icon_path: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.title(f"Matikan Alarm — {format_short_date(target_date)}")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        if icon_path:
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

        self._s = scale
        self._date = target_date
        self._prayer_items = prayer_items
        self._on_save = on_save
        self._vars: dict[str, tk.BooleanVar] = {}

        P = self._px
        box = tk.Frame(self, bg=BG_CARD, highlightbackground=BORDER_HI, highlightthickness=1, padx=P(18), pady=P(14))
        box.pack(fill="both", expand=True, padx=P(8), pady=P(8))

        tk.Label(box, text="🔕  MATIKAN BUNYI KARENA ACARA", font=(FONT, 11, "bold"),
                 fg=TEXT, bg=BG_CARD, anchor="w").pack(fill="x")
        tk.Label(box, text=format_tanggal_indo(target_date), font=(FONT, 10, "bold"),
                 fg=BLUE_SOFT, bg=BG_CARD, anchor="w").pack(fill="x", pady=(P(2), P(10)))

        all_checked = len(current_prayers) >= len(prayer_items)
        self._all_var = tk.BooleanVar(value=all_checked)
        tk.Checkbutton(
            box, text="Matikan SEMUA waktu seharian (Imsak s/d Isya)",
            variable=self._all_var, command=self._toggle_all,
            bg=BG_ROW, fg="#DBEAFE", selectcolor=BG_INPUT,
            activebackground=BG_ROW, activeforeground="#FFFFFF",
            font=(FONT, 9, "bold"), anchor="w", padx=P(8), pady=P(5),
        ).pack(fill="x", pady=(0, P(8)))

        is_fri = target_date.weekday() == 4
        grid = tk.Frame(box, bg=BG_CARD)
        grid.pack(fill="x", pady=(0, P(10)))
        for idx, (pid, pname, icon, _) in enumerate(prayer_items):
            v = tk.BooleanVar(value=pid in current_prayers)
            self._vars[pid] = v
            disp_name = "Jumat" if (pid == "dzuhur" and is_fri) else pname
            disp_icon = "🕌" if (pid == "dzuhur" and is_fri) else icon
            cb = tk.Checkbutton(
                grid, text=f"{disp_icon}  {disp_name}", variable=v, command=self._sync_all_box,
                bg=BG_CARD, fg=TEXT, selectcolor=BG_INPUT,
                activebackground=BG_CARD, activeforeground=TEXT,
                font=(FONT, 10), anchor="w", width=13,
            )
            cb.grid(row=idx // 2, column=idx % 2, sticky="w", padx=P(4), pady=P(3))

        tk.Label(box, text="Catatan acara (opsional, mis. Pengajian / Rapat):",
                 font=(FONT, 8), fg=TEXT_2, bg=BG_CARD, anchor="w").pack(fill="x")
        self._note_var = tk.StringVar(value=current_note)
        tk.Entry(
            box, textvariable=self._note_var, bg=BG_INPUT, fg=TEXT,
            insertbackground=TEXT, relief="flat", highlightbackground=BORDER,
            highlightthickness=1, font=(FONT, 10),
        ).pack(fill="x", ipady=P(5), pady=(P(4), P(12)))

        btns = tk.Frame(box, bg=BG_CARD)
        btns.pack(fill="x")
        tk.Button(
            btns, text="Hapus / Aktifkan Normal", command=self._clear,
            bg=RED_BG, fg="#FCA5A5", activebackground=RED, activeforeground="#FFFFFF",
            relief="flat", bd=0, font=(FONT, 9, "bold"), padx=P(10), pady=P(6), cursor="hand2",
        ).pack(side="left")
        tk.Button(
            btns, text="Simpan", command=self._save,
            bg=BLUE, fg="#FFFFFF", activebackground="#2563EB", activeforeground="#FFFFFF",
            relief="flat", bd=0, font=(FONT, 9, "bold"), padx=P(18), pady=P(6), cursor="hand2",
        ).pack(side="right")

        _place_centered(self, parent)

    def _px(self, v: float) -> int:
        return int(round(v * self._s))

    def _toggle_all(self) -> None:
        val = self._all_var.get()
        for v in self._vars.values():
            v.set(val)

    def _sync_all_box(self) -> None:
        self._all_var.set(all(v.get() for v in self._vars.values()))

    def _clear(self) -> None:
        self._on_save(self._date, [], "")
        self.destroy()

    def _save(self) -> None:
        selected = [pid for pid, v in self._vars.items() if v.get()]
        self._on_save(self._date, selected, self._note_var.get().strip())
        self.destroy()


class EventListDialog(tk.Toplevel):
    """Popup Kotak 3: Daftar semua jadwal acara (alarm dimatikan) + tombol cepat Senyap Hari Ini."""

    def __init__(
        self,
        parent: tk.Misc,
        today_date: dt.date,
        mute_schedule: dict[str, dict[str, Any]],
        prayer_names: dict[str, str],
        all_prayer_ids: list[str],
        on_toggle_today_silent: Callable[[], None],
        on_edit_date: Callable[[dt.date], None],
        on_delete_date: Callable[[str], None],
        scale: float = 1.0,
        icon_path: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.title("Daftar Jadwal Acara (Alarm Dimatikan)")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        if icon_path:
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

        self._s = scale
        self._today = today_date
        self._mute_schedule = mute_schedule
        self._prayer_names = prayer_names
        self._all_ids = all_prayer_ids
        self._on_toggle_today = on_toggle_today_silent
        self._on_edit = on_edit_date
        self._on_delete = on_delete_date

        P = self._px
        self._box = tk.Frame(self, bg=BG_CARD, highlightbackground=BORDER_HI, highlightthickness=1, padx=P(16), pady=P(14))
        self._box.pack(fill="both", expand=True, padx=P(8), pady=P(8))

        hdr = tk.Frame(self._box, bg=BG_CARD)
        hdr.pack(fill="x", pady=(0, P(10)))
        tk.Label(hdr, text="📋  DAFTAR ACARA / ALARM DIMATIKAN", font=(FONT, 11, "bold"),
                 fg=TEXT, bg=BG_CARD).pack(side="left")

        today_str = today_date.strftime("%Y-%m-%d")
        today_entry = mute_schedule.get(today_str, {})
        today_all_muted = len(today_entry.get("prayers", [])) >= len(all_prayer_ids)
        tk.Button(
            hdr,
            text="🔊 Aktifkan Hari Ini" if today_all_muted else "🔇 Senyap Hari Ini",
            command=self._handle_today_quick,
            bg="#14452F" if today_all_muted else AMBER_BG,
            fg="#DCFCE7" if today_all_muted else AMBER_FG,
            activebackground=IOS_GREEN if today_all_muted else AMBER,
            activeforeground="#090C10",
            relief="flat", bd=0, font=(FONT, 9, "bold"), padx=P(10), pady=P(4), cursor="hand2",
        ).pack(side="right", padx=(P(16), 0))

        self._list_frame = tk.Frame(self._box, bg=BG_CARD)
        self._list_frame.pack(fill="both", expand=True)
        self._render_list()

        tk.Label(
            self._box,
            text="Tanggal acara yang sudah lewat akan dibersihkan otomatis, dan besoknya alarm kembali normal.",
            font=(FONT, 8), fg=TEXT_3, bg=BG_CARD, anchor="w",
        ).pack(fill="x", pady=(P(10), 0))

        _place_centered(self, parent)

    def _px(self, v: float) -> int:
        return int(round(v * self._s))

    def _render_list(self) -> None:
        P = self._px
        for w in self._list_frame.winfo_children():
            w.destroy()

        items = sorted(
            ((d_str, info) for d_str, info in self._mute_schedule.items() if info.get("prayers")),
            key=lambda x: x[0],
        )
        if not items:
            tk.Label(
                self._list_frame,
                text="Belum ada tanggal acara yang dimatikan.\nPilih tanggal di Kotak 1 lalu pilih waktu di Kotak 2.",
                font=(FONT, 9), fg=TEXT_2, bg=BG_ROW, justify="center", padx=P(24), pady=P(18),
            ).pack(fill="x")
            return

        for d_str, info in items:
            try:
                d_obj = dt.date.fromisoformat(d_str)
                tgl_txt = format_tanggal_indo(d_obj)
            except ValueError:
                d_obj = self._today
                tgl_txt = d_str
            is_fri = d_obj.weekday() == 4
            prayers = info.get("prayers", [])
            if len(prayers) >= len(self._all_ids):
                w_txt = "Semua Waktu (Seharian)"
            else:
                w_txt = ", ".join(
                    "Jumat" if (p == "dzuhur" and is_fri) else self._prayer_names.get(p, p)
                    for p in prayers
                )
            note = info.get("note", "").strip()
            if note:
                w_txt += f"  •  {note}"

            row = tk.Frame(self._list_frame, bg=BG_ROW, highlightbackground=BORDER, highlightthickness=1,
                           padx=P(10), pady=P(7))
            row.pack(fill="x", pady=P(3))

            info_col = tk.Frame(row, bg=BG_ROW)
            info_col.pack(side="left", fill="x", expand=True)
            tag = " (HARI INI)" if d_obj == self._today else ""
            tk.Label(info_col, text=f"📅 {tgl_txt}{tag}", font=(FONT, 9, "bold"),
                     fg=BLUE_SOFT if d_obj == self._today else TEXT, bg=BG_ROW, anchor="w").pack(fill="x")
            tk.Label(info_col, text=f"🔕 {w_txt}", font=(FONT, 9),
                     fg=AMBER_FG, bg=BG_ROW, anchor="w").pack(fill="x")

            tk.Button(
                row, text="Ubah", command=lambda do=d_obj: self._handle_edit(do),
                bg=BG_INPUT, fg=TEXT, activebackground=BORDER_HI, activeforeground="#FFFFFF",
                relief="flat", bd=0, font=(FONT, 8, "bold"), padx=P(8), pady=P(4), cursor="hand2",
            ).pack(side="right", padx=(P(6), 0))
            tk.Button(
                row, text="Hapus", command=lambda ds=d_str: self._handle_delete(ds),
                bg=RED_BG, fg="#FCA5A5", activebackground=RED, activeforeground="#FFFFFF",
                relief="flat", bd=0, font=(FONT, 8, "bold"), padx=P(8), pady=P(4), cursor="hand2",
            ).pack(side="right", padx=(P(8), 0))

    def _handle_today_quick(self) -> None:
        self._on_toggle_today()
        self.destroy()

    def _handle_edit(self, d_obj: dt.date) -> None:
        self.destroy()
        self._on_edit(d_obj)

    def _handle_delete(self, d_str: str) -> None:
        self._on_delete(d_str)
        self._render_list()


class JumatSettingsDialog(tk.Toplevel):
    """Popup Pengaturan Khusus Adzan Jumat (otomatis berlaku tiap hari Jumat)."""

    LEAD_CHOICES = [
        ("30 menit sebelum masuk Jumat (Standar)", 30),
        ("45 menit sebelum masuk Jumat", 45),
        ("60 menit (1 jam) sebelum masuk Jumat", 60),
    ]

    def __init__(
        self,
        parent: tk.Misc,
        jumat_cfg: dict[str, Any],
        sound_choices: list[str],
        custom_audio_label: str,
        custom_tarhim_label: str,
        on_browse_custom: Callable[[bool], str],
        on_test: Callable[[str], None],
        on_save: Callable[[dict[str, Any]], None],
        scale: float = 1.0,
        icon_path: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.title("Pengaturan Khusus Adzan Jumat")
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        if icon_path:
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

        self._s = scale
        self._cfg = dict(jumat_cfg)
        self._choices = list(sound_choices)
        self._custom_audio_label = custom_audio_label
        self._custom_tarhim_label = custom_tarhim_label
        self._on_browse = on_browse_custom
        self._on_test = on_test
        self._on_save = on_save

        P = self._px
        box = tk.Frame(self, bg=BG_CARD, highlightbackground=BORDER_HI, highlightthickness=1, padx=P(18), pady=P(14))
        box.pack(fill="both", expand=True, padx=P(8), pady=P(8))

        tk.Label(box, text="🕌  PENGATURAN KHUSUS ADZAN JUMAT", font=(FONT, 11, "bold"),
                 fg=TEXT, bg=BG_CARD, anchor="w").pack(fill="x")
        tk.Label(
            box,
            text="Berlaku otomatis setiap hari Jumat (jam resmi Kemenag sama dengan Dzuhur)",
            font=(FONT, 8), fg=BLUE_SOFT, bg=BG_CARD, anchor="w",
        ).pack(fill="x", pady=(P(2), P(10)))

        self._use_custom_var = tk.BooleanVar(value=bool(self._cfg.get("use_custom", True)))
        tk.Checkbutton(
            box, text="Gunakan pengaturan terpisah khusus Hari Jumat",
            variable=self._use_custom_var, command=self._sync_state,
            bg=BG_ROW, fg="#DBEAFE", selectcolor=BG_INPUT,
            activebackground=BG_ROW, activeforeground="#FFFFFF",
            font=(FONT, 9, "bold"), anchor="w", padx=P(8), pady=P(5),
        ).pack(fill="x", pady=(0, P(6)))

        self._enabled_var = tk.BooleanVar(value=bool(self._cfg.get("enabled", True)))
        self._chk_enabled = tk.Checkbutton(
            box,
            text="Bunyikan alarm otomatis di Hari Jumat (hilangkan centang bila ada muadzin langsung)",
            variable=self._enabled_var, command=self._sync_state,
            bg=BG_ROW, fg=TEXT, selectcolor=BG_INPUT,
            activebackground=BG_ROW, activeforeground="#FFFFFF",
            font=(FONT, 9), anchor="w", padx=P(8), pady=P(5), wraplength=P(380), justify="left",
        )
        self._chk_enabled.pack(fill="x", pady=(0, P(10)))

        tk.Label(box, text="Mulai Tarhim / Murottal sebelum Jumat:", font=(FONT, 8, "bold"),
                 fg=TEXT_2, bg=BG_CARD, anchor="w").pack(fill="x")
        cur_lead = int(self._cfg.get("lead_min", 30))
        lead_labels = [lbl for lbl, _ in self.LEAD_CHOICES]
        init_lead = next((lbl for lbl, val in self.LEAD_CHOICES if val == cur_lead), lead_labels[0])
        self._lead_var = tk.StringVar(value=init_lead)
        self._cmb_lead = ttk.Combobox(
            box, textvariable=self._lead_var, values=lead_labels,
            state="readonly", style="Dark.TCombobox", font=(FONT, 9), width=42,
        )
        self._cmb_lead.pack(fill="x", pady=(P(4), P(10)))

        tk.Label(box, text="Pilihan Suara Khusus Jumat:", font=(FONT, 8, "bold"),
                 fg=TEXT_2, bg=BG_CARD, anchor="w").pack(fill="x")
        self._sound_var = tk.StringVar()
        self._cmb_sound = ttk.Combobox(
            box, textvariable=self._sound_var, values=self._choices,
            state="readonly", style="Dark.TCombobox", font=(FONT, 9), width=42,
        )
        self._cmb_sound.pack(fill="x", pady=(P(4), P(8)))
        self._cmb_sound.bind("<<ComboboxSelected>>", self._on_sound_pick)
        self._refresh_sound_var()

        tip = tk.Label(
            box,
            text="💡 Tip Masjid: Pilih \"Tarhim Radio Yasmara saja\" jika ingin Tarhim menyala otomatis lalu berhenti tepat saat masuk waktu Jumat (agar muadzin langsung mengumandangkan Adzan Jumat).",
            font=(FONT, 8), fg="#BFDBFE", bg=BLUE_BG, anchor="w", justify="left",
            wraplength=P(390), padx=P(10), pady=P(8),
        )
        tip.pack(fill="x", pady=(P(2), P(12)))

        btns = tk.Frame(box, bg=BG_CARD)
        btns.pack(fill="x")
        tk.Button(
            btns, text="▶  Uji Jumat", command=self._handle_test,
            bg=BG_ROW, fg=EMERALD, activebackground=BORDER_HI, activeforeground="#FFFFFF",
            relief="flat", bd=0, font=(FONT, 9, "bold"), padx=P(12), pady=P(6), cursor="hand2",
        ).pack(side="left")
        tk.Button(
            btns, text="Simpan", command=self._handle_save,
            bg=BLUE, fg="#FFFFFF", activebackground="#2563EB", activeforeground="#FFFFFF",
            relief="flat", bd=0, font=(FONT, 9, "bold"), padx=P(20), pady=P(6), cursor="hand2",
        ).pack(side="right")

        self._sync_state()
        _place_centered(self, parent)

    def _px(self, v: float) -> int:
        return int(round(v * self._s))

    def _refresh_sound_var(self) -> None:
        lbl = self._cfg.get("sound_label", self._choices[0])
        if lbl == self._custom_audio_label and self._cfg.get("custom_file"):
            self._sound_var.set("📁 " + pathlib.Path(self._cfg["custom_file"]).name)
        elif lbl == self._custom_tarhim_label and self._cfg.get("custom_tarhim_file"):
            self._sound_var.set(f"📁 {pathlib.Path(self._cfg['custom_tarhim_file']).name} → Adzan Umum")
        else:
            self._sound_var.set(lbl)

    def _sync_state(self) -> None:
        use_c = self._use_custom_var.get()
        en = self._enabled_var.get()
        self._chk_enabled.configure(state="normal" if use_c else "disabled")
        cmb_state = "readonly" if (use_c and en) else "disabled"
        self._cmb_lead.configure(state=cmb_state)
        self._cmb_sound.configure(state=cmb_state)

    def _on_sound_pick(self, _e: Any = None) -> None:
        chosen = self._sound_var.get()
        if chosen == self._custom_audio_label:
            p = self._on_browse(False)
            if p:
                self._cfg["sound_label"] = self._custom_audio_label
                self._cfg["custom_file"] = p
            self._refresh_sound_var()
            return
        if chosen == self._custom_tarhim_label:
            p = self._on_browse(True)
            if p:
                self._cfg["sound_label"] = self._custom_tarhim_label
                self._cfg["custom_tarhim_file"] = p
            self._refresh_sound_var()
            return
        self._cfg["sound_label"] = chosen

    def _handle_test(self) -> None:
        self._on_test(self._cfg.get("sound_label", self._choices[0]))

    def _handle_save(self) -> None:
        lead_map = dict(self.LEAD_CHOICES)
        self._cfg["use_custom"] = bool(self._use_custom_var.get())
        self._cfg["enabled"] = bool(self._enabled_var.get())
        self._cfg["lead_min"] = int(lead_map.get(self._lead_var.get(), 30))
        self._on_save(self._cfg)
        self.destroy()
