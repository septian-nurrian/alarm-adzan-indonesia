"""
Skrip Build Otomatis untuk memaketkan Alarm Adzan Indonesia menjadi file .exe Windows
beserta paket portabel .zip siap dibagikan ke komputer lain tanpa install Python.
"""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
DIST_DIR = ROOT / "dist"
BUILD_DIR = ROOT / "build"
APP_NAME = "AlarmAdzanIndonesia"
OUT_APP_DIR = DIST_DIR / APP_NAME
OUT_ZIP = DIST_DIR / f"{APP_NAME}_Portable.zip"


def main() -> None:
    icon_file = ROOT / "data" / "app_icon.ico"
    cities_file = ROOT / "data" / "kota_indonesia.json"
    sounds_dir = ROOT / "sounds"

    for req in (icon_file, cities_file, sounds_dir):
        if not req.exists():
            raise SystemExit(f"Aset wajib tidak ditemukan: {req}")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--onedir",
        "--name",
        APP_NAME,
        "--icon",
        str(icon_file),
        "--add-data",
        f"{cities_file};data",
        "--add-data",
        f"{icon_file};data",
        "--add-data",
        f"{sounds_dir};sounds",
        str(ROOT / "alarm_adzan.py"),
    ]
    print("Menjalankan PyInstaller...")
    subprocess.check_call(cmd, cwd=str(ROOT))

    # Salin panduan singkat ke dalam folder distribusi
    readme_src = ROOT / "README.md"
    if readme_src.exists():
        shutil.copy2(readme_src, OUT_APP_DIR / "CARA_PAKAI.txt")

    # Buat file ZIP portabel siap kirim/upload ke GitHub Releases
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()
    print(f"Membuat arsip portabel {OUT_ZIP.name}...")
    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fpath in sorted(OUT_APP_DIR.rglob("*")):
            if fpath.is_file():
                arcname = pathlib.Path(APP_NAME) / fpath.relative_to(OUT_APP_DIR)
                zf.write(fpath, arcname=str(arcname))

    exe_path = OUT_APP_DIR / f"{APP_NAME}.exe"
    print(f"\n[SELESAI] EXE siap pakai : {exe_path} ({exe_path.stat().st_size // 1024} KB)")
    print(f"[SELESAI] ZIP portabel   : {OUT_ZIP} ({OUT_ZIP.stat().st_size // (1024 * 1024)} MB)")


if __name__ == "__main__":
    main()
