# Alarm Imsak, Tarhim & Jadwal Adzan Seluruh Indonesia

Aplikasi alarm serba otomatis untuk waktu **Tarhim/Syiir Pra-Adzan, Imsak, Subuh, Dzuhur, Ashar, Maghrib, dan Isya** berdasarkan jadwal resmi **Bimas Islam Kementerian Agama RI** untuk seluruh **517 Kabupaten/Kota Indonesia (WIB, WITA, WIT)**.

Tersedia dalam **3 versi siap pakai** dalam satu repositori ini:

---

## 1. Aplikasi Desktop Windows (`.exe`) — Sudah Jadi!
- Langsung jalankan: **`dist/AlarmAdzanIndonesia/AlarmAdzanIndonesia.exe`**
- Paket siap kirim ke PC/laptop lain (tanpa Python): **`dist/AlarmAdzanIndonesia_Portable.zip`**
- Fitur khusus Windows: **Autostart saat Windows hidup**, **System Tray** (ikon bulan sabit di pojok kanan bawah), pengaman satu instansi, lokasi otomatis, Tarhim menyatu di tabel, dan **Kotak 1–2–3 Jadwal Acara**.
- Build ulang `.exe` kapan saja: `python build_exe.py`

---

## 2. Aplikasi Web / PWA (`web_app/`) — Bisa Langsung Dipakai di HP Android, iPhone, & PC!
Folder **`web_app/`** adalah aplikasi web mandiri (Progressive Web App) dengan tampilan dan fitur yang sama persis:
- **517 Kota Indonesia + Lokasi Otomatis + Jadwal Resmi Kemenag RI (Online + Offline)**
- **Tarhim Radio Yasmara** (`-60 mnt` Subuh 1x, `-30 mnt` lainnya → otomatis sambung Adzan)
- **Kotak 1–2–3 (Kalender Acara, Matikan Waktu, Daftar Acara & Senyap Hari Ini)**
- **Cara publikasi gratis agar orang lain tinggal buka link & install ke layar HP:**
  - Drag-and-drop folder **`web_app/`** ke **Cloudflare Pages** / **Netlify Drop** / **Vercel**, atau aktifkan **GitHub Pages**!
  - Pengguna HP tinggal buka link di Chrome/Safari → klik **"Install ke Layar Utama"**.

---

## 3. Aplikasi Android Asli (`.apk`) — Siap Build Otomatis di Cloud (Tanpa Install Android Studio!)
Folder **`android_apk/`** adalah proyek Android Kotlin asli yang membungkus `web_app/` dengan **AlarmManager + Foreground MediaPlayback Service + WakeLock + BootReceiver**, sehingga **Tarhim & Adzan tetap berbunyi tepat waktu meski layar HP terkunci atau HP baru dinyalakan ulang**.

Karena di laptop ini belum terpasang Java/Android SDK, sudah saya siapkan **build cloud gratis otomatis** via **GitHub Actions** (`.github/workflows/build-apk.yml`):
1. Buat repositori baru di **GitHub** dan upload/push isi folder proyek ini.
2. Buka tab **Actions** di GitHub → workflow **"Build APK Android & Deploy Web PWA"** otomatis berjalan (±2–3 menit).
3. Setelah centang hijau, buka hasil run tersebut → unduh **`AlarmAdzanIndonesia-APK`** → ekstrak **`AlarmAdzanIndonesia.apk`** → kirim & install langsung ke HP Android siapa saja!
