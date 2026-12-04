"""
Integrasi Native Windows (tanpa library eksternal / tanpa pip install):
1) Pembuat ikon aplikasi bulan sabit emas-emerald (.ico)
2) Autostart otomatis saat Windows menyala (HKCU\\...\\Run via pythonw.exe --background)
3) Pengaman satu instansi (mencegah 2 alarm berjalan bersamaan; membuka jendela yang sudah ada)
4) Ikon System Tray Windows asli (Shell_NotifyIconW) dengan menu klik kanan & notifikasi balon
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import math
import pathlib
import struct
import sys
import threading
import winreg
from typing import Callable

RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE_NAME = "AlarmAdzanIndonesia"
MUTEX_NAME = "Local\\AlarmAdzanIndonesia_SingleInstance_v1"
TRAY_CLASS_NAME = "AlarmAdzanIndonesiaTrayWndClass"

# Konstanta Win32
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_COMMAND = 0x0111
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_APP = 0x8000
WM_TRAYICON = WM_APP + 1
WM_SHOW_EXISTING = WM_APP + 2

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010
NIIF_INFO = 0x00000001

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00000040
IDI_APPLICATION = 32512

MF_STRING = 0x00000000
MF_SEPARATOR = 0x00000800
TPM_LEFTALIGN = 0x0000
TPM_BOTTOMALIGN = 0x0020
TPM_RIGHTBUTTON = 0x0002

ID_MENU_SHOW = 1001
ID_MENU_DETECT = 1002
ID_MENU_STOP = 1003
ID_MENU_EXIT = 1004

ERROR_ALREADY_EXISTS = 183

# Tipe 64-bit aman untuk Windows
LRESULT = ctypes.c_ssize_t
WPARAM = ctypes.c_size_t
LPARAM = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, WPARAM, LPARAM)


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HICON),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", GUID),
        ("hBalloonIcon", wintypes.HICON),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", WPARAM),
        ("lParam", LPARAM),
        ("time", wintypes.DWORD),
        ("pt", POINT),
        ("lPrivate", wintypes.DWORD),
    ]


_user32 = ctypes.windll.user32
_kernel32 = ctypes.windll.kernel32
_shell32 = ctypes.windll.shell32

_user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM]
_user32.DefWindowProcW.restype = LRESULT
_user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
]
_user32.CreateWindowExW.restype = wintypes.HWND
_user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
_user32.FindWindowW.restype = wintypes.HWND
_user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM]
_user32.PostMessageW.restype = wintypes.BOOL
_user32.LoadImageW.argtypes = [
    wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
    ctypes.c_int, ctypes.c_int, wintypes.UINT,
]
_user32.LoadImageW.restype = wintypes.HANDLE
_user32.LoadIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]
_user32.LoadIconW.restype = wintypes.HICON
_user32.CreatePopupMenu.restype = wintypes.HMENU
_user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
_user32.SetMenuDefaultItem.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.UINT]
_user32.TrackPopupMenu.argtypes = [
    wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, wintypes.HWND, wintypes.LPVOID,
]
_user32.DestroyMenu.argtypes = [wintypes.HMENU]
_user32.DestroyIcon.argtypes = [wintypes.HICON]
_user32.DestroyWindow.argtypes = [wintypes.HWND]
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]
_user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
_user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
_user32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
_user32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
_user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
_user32.UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HINSTANCE]
_kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
_kernel32.GetModuleHandleW.restype = wintypes.HMODULE
_kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
_kernel32.CreateMutexW.restype = wintypes.HANDLE
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
_shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
_shell32.Shell_NotifyIconW.restype = wintypes.BOOL


# ------------------------------------------------------------------ 1. Ikon Aplikasi (.ico)
def ensure_app_icon(icon_path: pathlib.Path) -> pathlib.Path:
    """Buat file ikon 32x32 BGRA bulan sabit emas dengan latar hijau zamrud jika belum ada."""
    if icon_path.exists() and icon_path.stat().st_size > 1000:
        return icon_path
    icon_path.parent.mkdir(parents=True, exist_ok=True)
    size = 32
    pixels = bytearray()

    # BMP dalam ICO disimpan dari baris bawah ke atas (bottom-up)
    for y_inv in range(size):
        y = size - 1 - y_inv
        for x in range(size):
            dx = x - 15.5
            dy = y - 15.5
            dist = math.hypot(dx, dy)

            if dist > 15.2:
                b, g, r, a = 0, 0, 0, 0
            elif dist > 13.6:
                # Bingkai emas lembut di tepi lingkaran
                b, g, r, a = 32, 185, 234, 255
            else:
                # Latar lingkaran hijau zamrud gelap
                b, g, r, a = 42, 62, 18, 255
                # Bulan sabit emas (lingkaran luar di (14, 16) dikurangi lingkaran dalam di (18.2, 14.3))
                d_outer = math.hypot(x - 14.2, y - 16.0)
                d_inner = math.hypot(x - 18.6, y - 14.0)
                if d_outer <= 9.2 and d_inner >= 7.6:
                    b, g, r, a = 21, 204, 250, 255
                # Bintang kecil 4-ujung di kanan atas bulan
                sx = abs(x - 21.0)
                sy = abs(y - 12.2)
                if (sx + sy <= 2.7) or (sx <= 0.7 and sy <= 3.1) or (sy <= 0.7 and sx <= 3.1):
                    b, g, r, a = 75, 224, 254, 255

            pixels.extend((b, g, r, a))

    # AND mask (32 baris x 4 byte = 128 byte, 0 = pakai alpha channel)
    and_mask = bytes(size * 4)
    bmp_header = struct.pack(
        "<IIIHHIIIIII",
        40,              # biSize
        size,            # biWidth
        size * 2,        # biHeight (XOR + AND)
        1,               # biPlanes
        32,              # biBitCount (BGRA)
        0,               # biCompression (BI_RGB)
        len(pixels) + len(and_mask),
        0, 0, 0, 0,
    )
    dib = bmp_header + bytes(pixels) + and_mask
    ico_header = struct.pack("<HHH", 0, 1, 1)
    ico_entry = struct.pack(
        "<BBBBHHII",
        size, size, 0, 0, 1, 32, len(dib), 6 + 16,
    )
    icon_path.write_bytes(ico_header + ico_entry + dib)
    return icon_path


# ------------------------------------------------------------------ 2. Autostart Windows
def _get_pythonw_exe() -> str:
    exe = pathlib.Path(sys.executable)
    pw = exe.with_name("pythonw.exe")
    return str(pw if pw.exists() else exe)


def get_startup_command(script_path: pathlib.Path) -> str:
    if getattr(sys, "frozen", False):
        return f'"{pathlib.Path(sys.executable).resolve()}" --background'
    return f'"{_get_pythonw_exe()}" "{script_path.resolve()}" --background'


def is_startup_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, RUN_VALUE_NAME)
            return bool(str(val).strip())
    except FileNotFoundError:
        return False
    except Exception:
        return False


def set_startup_enabled(enabled: bool, script_path: pathlib.Path) -> bool:
    """Aktifkan atau nonaktifkan jalankan otomatis saat Windows dinyalakan."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(key, RUN_VALUE_NAME, 0, winreg.REG_SZ, get_startup_command(script_path))
            else:
                try:
                    winreg.DeleteValue(key, RUN_VALUE_NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


# ------------------------------------------------------------------ 3. Single Instance Guard
class SingleInstanceGuard:
    """Mencegah dua aplikasi berjalan bersamaan agar alarm tidak berbunyi dobel."""

    def __init__(self) -> None:
        self._handle = _kernel32.CreateMutexW(None, False, MUTEX_NAME)
        self.already_running = _kernel32.GetLastError() == ERROR_ALREADY_EXISTS

    def notify_existing_to_show(self) -> bool:
        hwnd = _user32.FindWindowW(TRAY_CLASS_NAME, None)
        if hwnd:
            _user32.PostMessageW(hwnd, WM_SHOW_EXISTING, 0, 0)
            return True
        return False

    def release(self) -> None:
        if self._handle:
            _kernel32.CloseHandle(self._handle)
            self._handle = None


# ------------------------------------------------------------------ 4. Native Windows System Tray
class SystemTrayIcon:
    def __init__(
        self,
        icon_path: pathlib.Path,
        tooltip: str,
        on_show: Callable[[], None],
        on_detect_location: Callable[[], None],
        on_stop_audio: Callable[[], None],
        on_exit: Callable[[], None],
    ) -> None:
        self._icon_path = icon_path
        self._tooltip = tooltip[:127]
        self._on_show = on_show
        self._on_detect = on_detect_location
        self._on_stop = on_stop_audio
        self._on_exit = on_exit

        self._hwnd: wintypes.HWND | None = None
        self._hicon: wintypes.HICON | None = None
        self._own_icon = False
        self._ready = threading.Event()
        self._thread: threading.Thread | None = None
        self._wndproc_ref = WNDPROC(self._wndproc)
        self._running = False

    def start(self) -> bool:
        if self._running:
            return True
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self._ready.wait(timeout=3.0)
        return bool(self._hwnd)

    def update_tooltip(self, tooltip: str) -> None:
        self._tooltip = tooltip[:127]
        if not self._hwnd:
            return
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self._hwnd
        nid.uID = 1
        nid.uFlags = NIF_TIP
        nid.szTip = self._tooltip
        _shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    def show_balloon(self, title: str, message: str) -> None:
        if not self._hwnd:
            return
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self._hwnd
        nid.uID = 1
        nid.uFlags = NIF_INFO
        nid.szInfoTitle = title[:63]
        nid.szInfo = message[:255]
        nid.dwInfoFlags = NIIF_INFO
        _shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    def stop(self) -> None:
        self._running = False
        if self._hwnd:
            _user32.PostMessageW(self._hwnd, WM_CLOSE, 0, 0)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def _run_loop(self) -> None:
        hinst = _kernel32.GetModuleHandleW(None)
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.lpfnWndProc = self._wndproc_ref
        wc.hInstance = hinst
        wc.lpszClassName = TRAY_CLASS_NAME
        _user32.RegisterClassExW(ctypes.byref(wc))

        hwnd = _user32.CreateWindowExW(
            0, TRAY_CLASS_NAME, "AlarmAdzanTray", 0,
            0, 0, 0, 0, None, None, hinst, None,
        )
        self._hwnd = hwnd
        if not hwnd:
            self._ready.set()
            return

        # Muat ikon .ico kustom (cadangan ikon aplikasi standar Windows)
        if self._icon_path.exists():
            loaded = _user32.LoadImageW(
                None, str(self._icon_path.resolve()), IMAGE_ICON, 0, 0,
                LR_LOADFROMFILE | LR_DEFAULTSIZE,
            )
            if loaded:
                self._hicon = loaded
                self._own_icon = True
        if not self._hicon:
            self._hicon = _user32.LoadIconW(None, ctypes.cast(IDI_APPLICATION, wintypes.LPCWSTR))

        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = hwnd
        nid.uID = 1
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_TRAYICON
        nid.hIcon = self._hicon
        nid.szTip = self._tooltip
        _shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
        self._ready.set()

        msg = MSG()
        while _user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            _user32.TranslateMessage(ctypes.byref(msg))
            _user32.DispatchMessageW(ctypes.byref(msg))

        # Bersihkan ikon tray saat keluar
        nid_del = NOTIFYICONDATAW()
        nid_del.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid_del.hWnd = hwnd
        nid_del.uID = 1
        _shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid_del))
        if self._own_icon and self._hicon:
            _user32.DestroyIcon(self._hicon)
        self._hwnd = None
        _user32.UnregisterClassW(TRAY_CLASS_NAME, hinst)

    def _show_context_menu(self, hwnd: wintypes.HWND) -> None:
        menu = _user32.CreatePopupMenu()
        if not menu:
            return
        _user32.AppendMenuW(menu, MF_STRING, ID_MENU_SHOW, "Buka Alarm Adzan")
        _user32.AppendMenuW(menu, MF_STRING, ID_MENU_DETECT, "Deteksi Lokasi Otomatis")
        _user32.AppendMenuW(menu, MF_STRING, ID_MENU_STOP, "Hentikan Suara")
        _user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        _user32.AppendMenuW(menu, MF_STRING, ID_MENU_EXIT, "Keluar Aplikasi")
        _user32.SetMenuDefaultItem(menu, ID_MENU_SHOW, 0)

        pt = POINT()
        _user32.GetCursorPos(ctypes.byref(pt))
        _user32.SetForegroundWindow(hwnd)
        _user32.TrackPopupMenu(
            menu, TPM_LEFTALIGN | TPM_BOTTOMALIGN | TPM_RIGHTBUTTON,
            pt.x, pt.y, 0, hwnd, None,
        )
        _user32.PostMessageW(hwnd, 0, 0, 0)
        _user32.DestroyMenu(menu)

    def _wndproc(self, hwnd: wintypes.HWND, msg: int, wparam: int, lparam: int) -> int:
        if msg == WM_TRAYICON:
            ev = lparam & 0xFFFF
            if ev in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                self._on_show()
            elif ev == WM_RBUTTONUP:
                self._show_context_menu(hwnd)
            return 0
        if msg == WM_SHOW_EXISTING:
            self._on_show()
            return 0
        if msg == WM_COMMAND:
            cmd_id = wparam & 0xFFFF
            if cmd_id == ID_MENU_SHOW:
                self._on_show()
            elif cmd_id == ID_MENU_DETECT:
                self._on_detect()
            elif cmd_id == ID_MENU_STOP:
                self._on_stop()
            elif cmd_id == ID_MENU_EXIT:
                self._on_exit()
            return 0
        if msg == WM_CLOSE:
            _user32.DestroyWindow(hwnd)
            return 0
        if msg == WM_DESTROY:
            _user32.PostQuitMessage(0)
            return 0
        return _user32.DefWindowProcW(hwnd, msg, wparam, lparam)
