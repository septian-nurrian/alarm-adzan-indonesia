"""
Komponen Popup Kalender & Penjadwalan Matikan Alarm (Acara) untuk Alarm Adzan Indonesia.
100% Tkinter murni (tanpa library eksternal) dengan tema Dark Emerald & Gold.
"""

from __future__ import annotations

import calendar
import datetime as dt
import tkinter as tk
from typing import Any, Callable

from jadwal_service import BULAN_INDONESIA, format_tanggal_indo

BG_MAIN = "#0B1613"
BG_CARD = "#12251F"
BG_ROW = "#162E26"
BG_INPUT = "#19352C"
BORDER = "#23463A"
GOLD = "#EAB308"
EMERALD = "#10B981"
AMBER = "#F59E0B"
RED = "#EF4444"
TEXT = "#F1F5F9"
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
        box = tk.Frame(self, bg=BG_CARD, highlightbackground=GOLD, highlightthickness=1, padx=P(14), pady=P(12))
        box.pack(fill="both", expand=True, padx=P(8), pady=P(8))

        # Navigasi Bulan & Tahun
        nav = tk.Frame(box, bg=BG_CARD)
        nav.pack(fill="x", pady=(0, P(8)))

        def nav_btn(txt: str, cmd: Callable[[], None]) -> tk.Button:
            return tk.Button(
                nav, text=txt, command=cmd, bg=BG_INPUT, fg=TEXT,
                activebackground=BORDER, activeforeground=GOLD,
                relief="flat", bd=0, font=(FONT, 9, "bold"),
                padx=P(8), pady=P(3), cursor="hand2",
            )

        nav_btn("«", lambda: self._shift_year(-1)).pack(side="left")
        nav_btn("‹", lambda: self._shift_month(-1)).pack(side="left", padx=(P(4), 0))
        self.lbl_ym = tk.Label(nav, text="", font=(FONT, 11, "bold"), fg=GOLD, bg=BG_CARD, width=16)
        self.lbl_ym.pack(side="left", expand=True, fill="x")
        nav_btn("»", lambda: self._shift_year(1)).pack(side="right")
        nav_btn("›", lambda: self._shift_month(1)).pack(side="right", padx=(0, P(4)))

        # Grid Hari
        self.grid_frame = tk.Frame(box, bg=BG_CARD)
        self.grid_frame.pack()

        # Legenda & Tombol Hari Ini
        foot = tk.Frame(box, bg=BG_CARD)
        foot.pack(fill="x", pady=(P(10), 0))
        tk.Label(
            foot, text="● Oranye = ada waktu dimatikan", font=(FONT, 8),
            fg=AMBER, bg=BG_CARD,
        ).pack(side="left")
        tk.Button(
            foot, text="Hari Ini", command=lambda: self._pick(self._today),
            bg=BORDER, fg=EMERALD, activebackground="#295C4A", activeforeground=TEXT,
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
                fg=AMBER if c == 6 else TEXT_3, bg=BG_CARD, width=4,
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
                    bg, fg = EMERALD, "#04130E"
                elif is_muted:
                    bg, fg = "#5C3410", "#FDE68A"
                elif is_today:
                    bg, fg = "#1F4637", GOLD
                else:
                    bg = BG_ROW if in_month else BG_CARD
                    fg = TEXT if in_month else TEXT_3

                label = f"{d.day}•" if is_muted and not is_sel else str(d.day)
                btn = tk.Button(
                    self.grid_frame, text=label, width=4, pady=P(4),
                    bg=bg, fg=fg, activebackground=BORDER, activeforeground=TEXT,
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
        box = tk.Frame(self, bg=BG_CARD, highlightbackground=GOLD, highlightthickness=1, padx=P(18), pady=P(14))
        box.pack(fill="both", expand=True, padx=P(8), pady=P(8))

        tk.Label(box, text="🔕  MATIKAN BUNYI KARENA ACARA", font=(FONT, 11, "bold"),
                 fg=GOLD, bg=BG_CARD, anchor="w").pack(fill="x")
        tk.Label(box, text=format_tanggal_indo(target_date), font=(FONT, 10, "bold"),
                 fg=TEXT, bg=BG_CARD, anchor="w").pack(fill="x", pady=(P(2), P(10)))

        # Centang Semua Waktu
        all_checked = len(current_prayers) >= len(prayer_items)
        self._all_var = tk.BooleanVar(value=all_checked)
        tk.Checkbutton(
            box, text="Matikan SEMUA waktu seharian (Imsak s/d Isya)",
            variable=self._all_var, command=self._toggle_all,
            bg=BG_ROW, fg=GOLD, selectcolor=BG_INPUT,
            activebackground=BG_ROW, activeforeground=GOLD,
            font=(FONT, 9, "bold"), anchor="w", padx=P(8), pady=P(5),
        ).pack(fill="x", pady=(0, P(8)))

        grid = tk.Frame(box, bg=BG_CARD)
        grid.pack(fill="x", pady=(0, P(10)))
        for idx, (pid, pname, icon, _) in enumerate(prayer_items):
            v = tk.BooleanVar(value=pid in current_prayers)
            self._vars[pid] = v
            cb = tk.Checkbutton(
                grid, text=f"{icon}  {pname}", variable=v, command=self._sync_all_box,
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
            insertbackground=TEXT, relief="flat", font=(FONT, 10),
        ).pack(fill="x", ipady=P(5), pady=(P(4), P(12)))

        btns = tk.Frame(box, bg=BG_CARD)
        btns.pack(fill="x")
        tk.Button(
            btns, text="Hapus / Aktifkan Normal", command=self._clear,
            bg="#3B1D1D", fg="#FCA5A5", activebackground=RED, activeforeground="#FFFFFF",
            relief="flat", bd=0, font=(FONT, 9, "bold"), padx=P(10), pady=P(6), cursor="hand2",
        ).pack(side="left")
        tk.Button(
            btns, text="Simpan", command=self._save,
            bg="#155E46", fg="#ECFDF5", activebackground=EMERALD, activeforeground="#04130E",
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
        self._box = tk.Frame(self, bg=BG_CARD, highlightbackground=GOLD, highlightthickness=1, padx=P(16), pady=P(14))
        self._box.pack(fill="both", expand=True, padx=P(8), pady=P(8))

        hdr = tk.Frame(self._box, bg=BG_CARD)
        hdr.pack(fill="x", pady=(0, P(10)))
        tk.Label(hdr, text="📋  DAFTAR ACARA / ALARM DIMATIKAN", font=(FONT, 11, "bold"),
                 fg=GOLD, bg=BG_CARD).pack(side="left")

        today_str = today_date.strftime("%Y-%m-%d")
        today_entry = mute_schedule.get(today_str, {})
        today_all_muted = len(today_entry.get("prayers", [])) >= len(all_prayer_ids)
        tk.Button(
            hdr,
            text="🔊 Aktifkan Hari Ini" if today_all_muted else "🔇 Senyap Hari Ini",
            command=self._handle_today_quick,
            bg="#155E46" if today_all_muted else "#5C3410",
            fg="#ECFDF5" if today_all_muted else "#FDE68A",
            activebackground=EMERALD if today_all_muted else AMBER,
            activeforeground="#04130E",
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
            prayers = info.get("prayers", [])
            if len(prayers) >= len(self._all_ids):
                w_txt = "Semua Waktu (Seharian)"
            else:
                w_txt = ", ".join(self._prayer_names.get(p, p) for p in prayers)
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
                     fg=GOLD if d_obj == self._today else TEXT, bg=BG_ROW, anchor="w").pack(fill="x")
            tk.Label(info_col, text=f"🔕 {w_txt}", font=(FONT, 9),
                     fg="#FDE68A", bg=BG_ROW, anchor="w").pack(fill="x")

            tk.Button(
                row, text="Ubah", command=lambda do=d_obj: self._handle_edit(do),
                bg=BG_INPUT, fg=TEXT, activebackground=BORDER, activeforeground=GOLD,
                relief="flat", bd=0, font=(FONT, 8, "bold"), padx=P(8), pady=P(4), cursor="hand2",
            ).pack(side="right", padx=(P(6), 0))
            tk.Button(
                row, text="Hapus", command=lambda ds=d_str: self._handle_delete(ds),
                bg="#3B1D1D", fg="#FCA5A5", activebackground=RED, activeforeground="#FFFFFF",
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
