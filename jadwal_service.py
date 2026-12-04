"""
Layanan Jadwal Sholat & Imsakiyah Seluruh Kota/Kabupaten Indonesia.
Sumber Utama : Data Bimas Islam Kementerian Agama RI (via EQuran.id v2 & myQuran v2)
Cadangan     : Cache Bulanan Lokal (Offline) + Perhitungan Hisab Astronomis Standar Kemenag RI
"""

from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from app_paths import CACHE_FILE, CITIES_FILE, DATA_DIR

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AlarmAdzanIndonesia/1.0",
    "Accept": "application/json",
}

HARI_INDONESIA = [
    "Senin",
    "Selasa",
    "Rabu",
    "Kamis",
    "Jumat",
    "Sabtu",
    "Minggu",
]

BULAN_INDONESIA = [
    "",
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
]

# Koordinat pendekatan ibu kota provinsi untuk perhitungan hisab offline darurat
PROVINCE_COORDS: dict[str, tuple[float, float]] = {
    "ACEH": (5.5483, 95.3238),
    "SUMATERA UTARA": (3.5952, 98.6722),
    "SUMATERA BARAT": (-0.9471, 100.4172),
    "RIAU": (0.5071, 101.4478),
    "KEPULAUAN RIAU": (0.9186, 104.4467),
    "JAMBI": (-1.6101, 103.6131),
    "SUMATERA SELATAN": (-2.9761, 104.7754),
    "KEPULAUAN BANGKA BELITUNG": (-2.1316, 106.1169),
    "BENGKULU": (-3.7928, 102.2608),
    "LAMPUNG": (-5.4292, 105.2610),
    "BANTEN": (-6.1200, 106.1503),
    "DKI JAKARTA": (-6.2088, 106.8456),
    "JAWA BARAT": (-6.9175, 107.6191),
    "JAWA TENGAH": (-6.9667, 110.4167),
    "D.I. YOGYAKARTA": (-7.7956, 110.3695),
    "DI YOGYAKARTA": (-7.7956, 110.3695),
    "JAWA TIMUR": (-7.2575, 112.7521),
    "KALIMANTAN BARAT": (-0.0263, 109.3425),
    "KALIMANTAN TENGAH": (-2.2136, 113.9108),
    "KALIMANTAN SELATAN": (-3.3194, 114.5908),
    "KALIMANTAN TIMUR": (-0.5022, 117.1536),
    "KALIMANTAN UTARA": (2.8375, 117.3653),
    "BALI": (-8.6705, 115.2126),
    "NUSA TENGGARA BARAT": (-8.5833, 116.1167),
    "NUSA TENGGARA TIMUR": (-10.1772, 123.6070),
    "SULAWESI UTARA": (1.4748, 124.8421),
    "GORONTALO": (0.5435, 123.0568),
    "SULAWESI TENGAH": (-0.8917, 119.8707),
    "SULAWESI BARAT": (-2.6747, 118.8885),
    "SULAWESI SELATAN": (-5.1477, 119.4327),
    "SULAWESI TENGGARA": (-3.9985, 122.5130),
    "MALUKU": (-3.6954, 128.1814),
    "MALUKU UTARA": (0.7893, 127.3756),
    "PAPUA": (-2.5337, 140.7181),
    "PAPUA BARAT": (-0.8615, 134.0620),
    "PAPUA SELATAN": (-8.4932, 140.4018),
    "PAPUA TENGAH": (-3.3639, 135.4964),
    "PAPUA PEGUNUNGAN": (-4.0931, 138.9519),
    "PAPUA BARAT DAYA": (-0.8762, 131.2558),
}


def format_tanggal_indo(d: dt.date) -> str:
    hari = HARI_INDONESIA[d.weekday()]
    bulan = BULAN_INDONESIA[d.month]
    return f"{hari}, {d.day:02d} {bulan} {d.year}"


def get_city_now(utc_offset: int, use_system_clock: bool = False) -> dt.datetime:
    if use_system_clock:
        return dt.datetime.now()
    tz = dt.timezone(dt.timedelta(hours=utc_offset))
    return dt.datetime.now(tz)


def load_cities() -> list[dict[str, Any]]:
    if CITIES_FILE.exists():
        try:
            items = json.loads(CITIES_FILE.read_text(encoding="utf-8"))
            if isinstance(items, list) and items:
                return items
        except Exception:
            pass
    # Fallback minimal jika file kota terhapus
    return [
        {"provinsi": "DKI Jakarta", "kabkota": "Kota Jakarta", "id_myquran": "1301", "zona": "WIB", "utc_offset": 7},
        {"provinsi": "Jawa Barat", "kabkota": "Kota Bandung", "id_myquran": "1219", "zona": "WIB", "utc_offset": 7},
        {"provinsi": "Jawa Tengah", "kabkota": "Kota Semarang", "id_myquran": "1433", "zona": "WIB", "utc_offset": 7},
        {"provinsi": "D.I. Yogyakarta", "kabkota": "Kota Yogyakarta", "id_myquran": "1505", "zona": "WIB", "utc_offset": 7},
        {"provinsi": "Jawa Timur", "kabkota": "Kota Surabaya", "id_myquran": "1638", "zona": "WIB", "utc_offset": 7},
        {"provinsi": "Sumatera Utara", "kabkota": "Kota Medan", "id_myquran": "0228", "zona": "WIB", "utc_offset": 7},
        {"provinsi": "Bali", "kabkota": "Kota Denpasar", "id_myquran": "1709", "zona": "WITA", "utc_offset": 8},
        {"provinsi": "Sulawesi Selatan", "kabkota": "Kota Makassar", "id_myquran": "2622", "zona": "WITA", "utc_offset": 8},
        {"provinsi": "Kalimantan Timur", "kabkota": "Kota Balikpapan", "id_myquran": "2308", "zona": "WITA", "utc_offset": 8},
        {"provinsi": "Papua", "kabkota": "Kota Jayapura", "id_myquran": "3329", "zona": "WIT", "utc_offset": 9},
    ]


def _http_json(url: str, method: str = "GET", payload: dict | None = None, timeout: int = 12) -> Any:
    data = None
    headers = dict(HEADERS)
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _load_cache() -> dict[str, Any]:
    if CACHE_FILE.exists():
        try:
            data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_cache(cache: dict[str, Any]) -> None:
    try:
        # Jaga ukuran cache tetap ringan (maks 36 bulan-kota terakhir)
        if len(cache) > 36:
            oldest_keys = list(cache.keys())[:-36]
            for k in oldest_keys:
                cache.pop(k, None)
        CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def _cache_key(city: dict[str, Any], year: int, month: int) -> str:
    return f"{city.get('provinsi', '')}|{city.get('kabkota', '')}|{year:04d}-{month:02d}"


def _clean_hhmm(val: str) -> str:
    raw = str(val or "00:00").strip()[:5]
    parts = raw.split(":")
    if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
        return f"{int(parts[0]):02d}:{int(parts[1]):02d}"
    return "00:00"


def fetch_month_equran(city: dict[str, Any], year: int, month: int) -> dict[str, dict[str, str]]:
    """Ambil jadwal 1 bulan penuh dari EQuran.id (sumber Bimas Islam Kemenag RI)."""
    res = _http_json(
        "https://equran.id/api/v2/shalat",
        method="POST",
        payload={
            "provinsi": city["provinsi"],
            "kabkota": city["kabkota"],
            "bulan": month,
            "tahun": year,
        },
    )
    data = res.get("data", {})
    jadwal_list = data.get("jadwal", []) if isinstance(data, dict) else []
    days: dict[str, dict[str, str]] = {}
    for item in jadwal_list:
        date_str = item.get("tanggal_lengkap")
        if not date_str and item.get("tanggal"):
            date_str = f"{year:04d}-{month:02d}-{int(item['tanggal']):02d}"
        if date_str:
            days[date_str] = {
                "imsak": _clean_hhmm(item.get("imsak", "")),
                "subuh": _clean_hhmm(item.get("subuh", "")),
                "terbit": _clean_hhmm(item.get("terbit", "")),
                "dhuha": _clean_hhmm(item.get("dhuha", "")),
                "dzuhur": _clean_hhmm(item.get("dzuhur", "")),
                "ashar": _clean_hhmm(item.get("ashar", "")),
                "maghrib": _clean_hhmm(item.get("maghrib", "")),
                "isya": _clean_hhmm(item.get("isya", "")),
            }
    if not days:
        raise ValueError("Data jadwal EQuran kosong")
    return days


def fetch_month_myquran(city: dict[str, Any], year: int, month: int) -> dict[str, dict[str, str]]:
    """Cadangan: Ambil jadwal 1 bulan penuh dari myQuran v2 (Bimas Islam Kemenag RI)."""
    mq_id = city.get("id_myquran", "")
    if not mq_id:
        keyword = urllib.parse.quote(
            city["kabkota"].upper().replace("KAB. ", "").replace("KOTA ", "").strip()
        )
        search_res = _http_json(f"https://api.myquran.com/v2/sholat/kota/cari/{keyword}")
        found = search_res.get("data", [])
        if found:
            mq_id = str(found[0].get("id", ""))
    if not mq_id:
        raise ValueError("ID kota myQuran tidak ditemukan")

    res = _http_json(f"https://api.myquran.com/v2/sholat/jadwal/{mq_id}/{year:04d}/{month:02d}")
    jadwal_list = res.get("data", {}).get("jadwal", [])
    days: dict[str, dict[str, str]] = {}
    for item in jadwal_list:
        date_str = item.get("date")
        if date_str:
            days[date_str] = {
                "imsak": _clean_hhmm(item.get("imsak", "")),
                "subuh": _clean_hhmm(item.get("subuh", "")),
                "terbit": _clean_hhmm(item.get("terbit", "")),
                "dhuha": _clean_hhmm(item.get("dhuha", "")),
                "dzuhur": _clean_hhmm(item.get("dzuhur", "")),
                "ashar": _clean_hhmm(item.get("ashar", "")),
                "maghrib": _clean_hhmm(item.get("maghrib", "")),
                "isya": _clean_hhmm(item.get("isya", "")),
            }
    if not days:
        raise ValueError("Data jadwal myQuran kosong")
    return days


def calculate_offline_kemenag(city: dict[str, Any], target_date: dt.date) -> dict[str, str]:
    """
    Perhitungan Hisab Astronomis Standar MABIMS / Kemenag RI (100% Offline):
    - Subuh   : sudut matahari -20.0 derajat + ihtiyat 2 menit
    - Terbit  : sudut matahari -0.833 derajat
    - Dhuha   : sudut matahari +4.5 derajat
    - Dzuhur  : kulminasi atas + ihtiyat 2 menit
    - Ashar   : bayangan = panjang benda + bayangan dzuhur (Syafi'i) + ihtiyat 2 menit
    - Maghrib : sudut matahari -0.833 derajat + ihtiyat 2 menit
    - Isya    : sudut matahari -18.0 derajat + ihtiyat 2 menit
    - Imsak   : 10 menit sebelum Subuh
    """
    prov_key = city.get("provinsi", "DKI JAKARTA").upper().strip()
    lat, lon = PROVINCE_COORDS.get(prov_key, (-6.2088, 106.8456))
    tz = float(city.get("utc_offset", 7))

    # Hari dalam tahun & aproksimasi deklinasi matahari + Equation of Time (menit)
    day_of_year = target_date.timetuple().tm_yday
    gamma = 2.0 * math.pi / 365.0 * (day_of_year - 1 + 0.5)

    eqtime = 229.18 * (
        0.000075
        + 0.001868 * math.cos(gamma)
        - 0.032077 * math.sin(gamma)
        - 0.014615 * math.cos(2 * gamma)
        - 0.040849 * math.sin(2 * gamma)
    )
    decl = (
        0.006918
        - 0.399912 * math.cos(gamma)
        + 0.070257 * math.sin(gamma)
        - 0.006758 * math.cos(2 * gamma)
        + 0.000907 * math.sin(2 * gamma)
        - 0.002697 * math.cos(3 * gamma)
        + 0.001480 * math.sin(3 * gamma)
    )

    lat_rad = math.radians(lat)
    noon_hours = 12.0 + tz - (lon / 15.0) - (eqtime / 60.0)

    def hour_angle(alt_deg: float) -> float:
        alt_rad = math.radians(alt_deg)
        cos_h = (math.sin(alt_rad) - math.sin(lat_rad) * math.sin(decl)) / (
            math.cos(lat_rad) * math.cos(decl)
        )
        cos_h = max(-1.0, min(1.0, cos_h))
        return math.degrees(math.acos(cos_h)) / 15.0

    # Ashar Syafi'i (faktor bayangan = 1)
    zenith_noon = abs(lat_rad - decl)
    ashar_alt_deg = math.degrees(math.atan(1.0 / (1.0 + math.tan(zenith_noon))))

    ihtiyat = 2.0 / 60.0  # 2 menit ihtiyat Kemenag
    subuh_h = noon_hours - hour_angle(-20.0) + ihtiyat
    imsak_h = subuh_h - (10.0 / 60.0)
    terbit_h = noon_hours - hour_angle(-0.833) - (1.0 / 60.0)
    dhuha_h = noon_hours - hour_angle(4.5)
    dzuhur_h = noon_hours + ihtiyat
    ashar_h = noon_hours + hour_angle(ashar_alt_deg) + ihtiyat
    maghrib_h = noon_hours + hour_angle(-0.833) + ihtiyat
    isya_h = noon_hours + hour_angle(-18.0) + ihtiyat

    def to_hhmm(hours_val: float) -> str:
        total_minutes = int(math.ceil((hours_val % 24.0) * 60.0 - 0.2))
        hh = (total_minutes // 60) % 24
        mm = total_minutes % 60
        return f"{hh:02d}:{mm:02d}"

    return {
        "imsak": to_hhmm(imsak_h),
        "subuh": to_hhmm(subuh_h),
        "terbit": to_hhmm(terbit_h),
        "dhuha": to_hhmm(dhuha_h),
        "dzuhur": to_hhmm(dzuhur_h),
        "ashar": to_hhmm(ashar_h),
        "maghrib": to_hhmm(maghrib_h),
        "isya": to_hhmm(isya_h),
    }


def get_schedule_for_date(
    city: dict[str, Any],
    target_date: dt.date,
    force_refresh: bool = False,
) -> tuple[dict[str, str], str]:
    """
    Mengembalikan tuple (jadwal_dict, keterangan_sumber).
    Otomatis memakai cache bulanan lokal agar instan dan hemat kuota,
    atau mengambil dari API Kemenag RI jika belum ada di cache.
    """
    date_str = target_date.strftime("%Y-%m-%d")
    key = _cache_key(city, target_date.year, target_date.month)
    cache = _load_cache()

    if not force_refresh and key in cache:
        month_entry = cache[key]
        days = month_entry.get("days", {})
        if date_str in days:
            src = month_entry.get("source", "Kemenag RI")
            return dict(days[date_str]), f"{src} (Tersimpan Lokal)"

    # Coba API Utama (EQuran.id - Bimas Islam Kemenag RI)
    for fetcher, label in [
        (fetch_month_equran, "Resmi Kemenag RI (EQuran)"),
        (fetch_month_myquran, "Resmi Kemenag RI (myQuran)"),
    ]:
        try:
            days = fetcher(city, target_date.year, target_date.month)
            if date_str in days:
                cache[key] = {"source": label, "days": days}
                _save_cache(cache)
                return dict(days[date_str]), label
        except Exception:
            continue

    # Jika sedang offline tapi pernah ada di cache lama
    if key in cache and date_str in cache[key].get("days", {}):
        return dict(cache[key]["days"][date_str]), "Cache Lokal Kemenag RI (Offline)"

    # Cadangan terakhir: Hisab Astronomis Standar Kemenag RI 100% Offline
    return calculate_offline_kemenag(city, target_date), "Hisab Standar Kemenag RI (Mode Offline)"


def apply_minute_offsets(schedule: dict[str, str], offsets: dict[str, int]) -> dict[str, str]:
    """Terapkan koreksi menit per waktu (mis. -2 atau +2 menit sesuai masjid setempat)."""
    adjusted: dict[str, str] = {}
    for k, hhmm in schedule.items():
        off = int(offsets.get(k, 0))
        if off == 0 or ":" not in hhmm:
            adjusted[k] = hhmm
            continue
        hh, mm = (int(x) for x in hhmm.split(":"))
        total = (hh * 60 + mm + off) % 1440
        adjusted[k] = f"{total // 60:02d}:{total % 60:02d}"
    return adjusted


# Pemetaan nama provinsi bahasa Inggris/Indonesia dari layanan geolokasi IP
REGION_ALIASES: dict[str, str] = {
    "aceh": "Aceh",
    "north sumatra": "Sumatera Utara",
    "sumatera utara": "Sumatera Utara",
    "west sumatra": "Sumatera Barat",
    "sumatera barat": "Sumatera Barat",
    "riau": "Riau",
    "riau islands": "Kepulauan Riau",
    "kepulauan riau": "Kepulauan Riau",
    "jambi": "Jambi",
    "south sumatra": "Sumatera Selatan",
    "sumatera selatan": "Sumatera Selatan",
    "bangka belitung": "Kepulauan Bangka Belitung",
    "bangka–belitung islands": "Kepulauan Bangka Belitung",
    "bangka-belitung islands": "Kepulauan Bangka Belitung",
    "bengkulu": "Bengkulu",
    "lampung": "Lampung",
    "banten": "Banten",
    "jakarta": "DKI Jakarta",
    "dki jakarta": "DKI Jakarta",
    "special capital region of jakarta": "DKI Jakarta",
    "jakarta raya": "DKI Jakarta",
    "west java": "Jawa Barat",
    "jawa barat": "Jawa Barat",
    "central java": "Jawa Tengah",
    "jawa tengah": "Jawa Tengah",
    "yogyakarta": "D.I. Yogyakarta",
    "special region of yogyakarta": "D.I. Yogyakarta",
    "daerah istimewa yogyakarta": "D.I. Yogyakarta",
    "d.i. yogyakarta": "D.I. Yogyakarta",
    "east java": "Jawa Timur",
    "jawa timur": "Jawa Timur",
    "west kalimantan": "Kalimantan Barat",
    "kalimantan barat": "Kalimantan Barat",
    "central kalimantan": "Kalimantan Tengah",
    "kalimantan tengah": "Kalimantan Tengah",
    "south kalimantan": "Kalimantan Selatan",
    "kalimantan selatan": "Kalimantan Selatan",
    "east kalimantan": "Kalimantan Timur",
    "kalimantan timur": "Kalimantan Timur",
    "north kalimantan": "Kalimantan Utara",
    "kalimantan utara": "Kalimantan Utara",
    "bali": "Bali",
    "west nusa tenggara": "Nusa Tenggara Barat",
    "nusa tenggara barat": "Nusa Tenggara Barat",
    "east nusa tenggara": "Nusa Tenggara Timur",
    "nusa tenggara timur": "Nusa Tenggara Timur",
    "north sulawesi": "Sulawesi Utara",
    "sulawesi utara": "Sulawesi Utara",
    "gorontalo": "Gorontalo",
    "central sulawesi": "Sulawesi Tengah",
    "sulawesi tengah": "Sulawesi Tengah",
    "west sulawesi": "Sulawesi Barat",
    "sulawesi barat": "Sulawesi Barat",
    "south sulawesi": "Sulawesi Selatan",
    "sulawesi selatan": "Sulawesi Selatan",
    "southeast sulawesi": "Sulawesi Tenggara",
    "sulawesi tenggara": "Sulawesi Tenggara",
    "maluku": "Maluku",
    "north maluku": "Maluku Utara",
    "maluku utara": "Maluku Utara",
    "papua": "Papua",
    "west papua": "Papua Barat",
    "papua barat": "Papua Barat",
}

PROVINCE_CAPITALS: dict[str, str] = {
    "Aceh": "Banda Aceh",
    "Sumatera Utara": "Medan",
    "Sumatera Barat": "Padang",
    "Riau": "Pekanbaru",
    "Kepulauan Riau": "Tanjungpinang",
    "Jambi": "Jambi",
    "Sumatera Selatan": "Palembang",
    "Kepulauan Bangka Belitung": "Pangkal Pinang",
    "Bengkulu": "Bengkulu",
    "Lampung": "Bandar Lampung",
    "Banten": "Serang",
    "DKI Jakarta": "Jakarta",
    "Jawa Barat": "Bandung",
    "Jawa Tengah": "Semarang",
    "D.I. Yogyakarta": "Yogyakarta",
    "Jawa Timur": "Surabaya",
    "Kalimantan Barat": "Pontianak",
    "Kalimantan Tengah": "Palangka Raya",
    "Kalimantan Selatan": "Banjarmasin",
    "Kalimantan Timur": "Samarinda",
    "Kalimantan Utara": "Tanjung Selor",
    "Bali": "Denpasar",
    "Nusa Tenggara Barat": "Mataram",
    "Nusa Tenggara Timur": "Kupang",
    "Sulawesi Utara": "Manado",
    "Gorontalo": "Gorontalo",
    "Sulawesi Tengah": "Palu",
    "Sulawesi Barat": "Mamuju",
    "Sulawesi Selatan": "Makassar",
    "Sulawesi Tenggara": "Kendari",
    "Maluku": "Ambon",
    "Maluku Utara": "Ternate",
    "Papua": "Jayapura",
    "Papua Barat": "Manokwari",
}


def _strip_area_prefix(name: str) -> str:
    s = name.lower().strip()
    for pfx in ("kota adm. ", "kab. adm. ", "kota ", "kabupaten ", "kab. ", "kab "):
        if s.startswith(pfx):
            s = s[len(pfx):]
    for sfx in (" city", " regency", " municipality"):
        if s.endswith(sfx):
            s = s[: -len(sfx)]
    return " ".join(s.replace("-", " ").split())


def _nearest_province_by_coords(lat: float, lon: float) -> str:
    """Cari nama provinsi terdekat berdasarkan koordinat (lat, lon)."""
    best_prov = ""
    best_dist = float("inf")
    for prov_upper, (plat, plon) in PROVINCE_COORDS.items():
        d2 = (lat - plat) ** 2 + (lon - plon) ** 2
        if d2 < best_dist:
            best_dist = d2
            best_prov = REGION_ALIASES.get(prov_upper.lower(), prov_upper.title())
    return best_prov


def _reverse_geocode_indonesia(lat: float, lon: float, timeout: int = 5) -> tuple[str, str]:
    """Terjemahkan koordinat (lat, lon) menjadi (nama_kabkota, nama_provinsi) di Indonesia."""
    url = (
        f"https://nominatim.openstreetmap.org/reverse?format=jsonv2"
        f"&lat={lat:.5f}&lon={lon:.5f}&zoom=10&addressdetails=1&accept-language=id"
    )
    try:
        data = _http_json(url, timeout=timeout)
        addr = data.get("address", {}) if isinstance(data, dict) else {}
        kab = (
            addr.get("city")
            or addr.get("county")
            or addr.get("municipality")
            or addr.get("town")
            or addr.get("city_district")
            or ""
        )
        state = addr.get("state") or ""
        return str(kab).strip(), str(state).strip()
    except Exception:
        return "", ""


def match_city_from_location(
    cities: list[dict[str, Any]],
    city_name: str,
    region_name: str = "",
    lat: float | None = None,
    lon: float | None = None,
) -> dict[str, Any] | None:
    """
    Cocokkan nama lokasi hasil deteksi otomatis dengan daftar 517 kota/kabupaten Kemenag RI,
    tanpa membedakan awalan 'Kota' maupun 'Kab.'.
    """
    if not cities:
        return None
    norm_city = _strip_area_prefix(city_name)
    norm_region_raw = region_name.lower().strip()
    mapped_prov = REGION_ALIASES.get(norm_region_raw, "")
    # Hindari salah cocok nama pulau generik seperti "java" -> "west java"
    if not mapped_prov and norm_region_raw and norm_region_raw not in ("java", "sumatra", "kalimantan", "sulawesi", "papua"):
        for k, v in REGION_ALIASES.items():
            if len(k) >= 5 and k in norm_region_raw:
                mapped_prov = v
                break
    if not mapped_prov and lat is not None and lon is not None:
        mapped_prov = _nearest_province_by_coords(lat, lon)

    # 1. Cocokkan nama kota/kabupaten (prioritas dalam provinsi yang sama jika terdeteksi)
    if norm_city:
        pools = (
            [c for c in cities if mapped_prov and c["provinsi"].lower() == mapped_prov.lower()],
            cities,
        )
        for pool in pools:
            if not pool:
                continue
            exact = [c for c in pool if _strip_area_prefix(c["kabkota"]) == norm_city]
            if exact:
                # Utamakan yang berawalan 'Kota' bila ada 2 nama kembar (selisih jadwal 0-1 menit)
                exact.sort(key=lambda x: (0 if x["kabkota"].lower().startswith("kota ") else 1))
                return exact[0]
            partial = [
                c for c in pool
                if len(_strip_area_prefix(c["kabkota"])) >= 4
                and (
                    _strip_area_prefix(c["kabkota"]) in norm_city
                    or norm_city in _strip_area_prefix(c["kabkota"])
                )
            ]
            if partial:
                return partial[0]

    # 2. Jika nama kecamatan/desa tidak ada di daftar, pakai ibu kota provinsi yang terdeteksi
    if mapped_prov:
        cap = _strip_area_prefix(PROVINCE_CAPITALS.get(mapped_prov, ""))
        prov_pool = [c for c in cities if c["provinsi"].lower() == mapped_prov.lower()]
        if prov_pool:
            if cap:
                cap_matches = [c for c in prov_pool if cap == _strip_area_prefix(c["kabkota"])]
                if cap_matches:
                    cap_matches.sort(key=lambda x: (0 if x["kabkota"].lower().startswith("kota ") else 1))
                    return cap_matches[0]
                for c in prov_pool:
                    if cap in _strip_area_prefix(c["kabkota"]):
                        return c
            return prov_pool[0]

    return None


def _parse_lat_lon(data: dict[str, Any]) -> tuple[float | None, float | None]:
    for lk, ok in (("latitude", "longitude"), ("lat", "lon")):
        if lk in data and ok in data:
            try:
                return float(data[lk]), float(data[ok])
            except Exception:
                pass
    loc = str(data.get("loc", "")).strip()
    if "," in loc:
        try:
            a, b = loc.split(",", 1)
            return float(a), float(b)
        except Exception:
            pass
    return None, None


def detect_current_city(
    cities: list[dict[str, Any]],
    timeout: int = 6,
) -> tuple[dict[str, Any] | None, str]:
    """Deteksi otomatis kota/kabupaten Indonesia berdasarkan IP & koordinat geografis saat ini."""
    providers = [
        ("http://ip-api.com/json/?fields=status,countryCode,regionName,city,lat,lon", "city", "regionName", "countryCode"),
        ("https://ipwho.is/", "city", "region", "country_code"),
        ("https://ipinfo.io/json", "city", "region", "country"),
    ]
    for url, city_k, reg_k, cc_k in providers:
        try:
            data = _http_json(url, timeout=timeout)
            if not isinstance(data, dict):
                continue
            if data.get("success") is False or data.get("status") == "fail":
                continue
            cc = str(data.get(cc_k, "")).upper().strip()
            if cc and cc != "ID":
                continue
            raw_city = str(data.get(city_k, "")).strip()
            raw_reg = str(data.get(reg_k, "")).strip()
            lat, lon = _parse_lat_lon(data)

            # Jika ada koordinat, cek dulu reverse-geocode agar nama kecamatan (mis. Gedangan)
            # otomatis dikenali ke Kabupaten/Kota & Provinsi resminya
            geo_city, geo_state = ("", "")
            if lat is not None and lon is not None:
                geo_city, geo_state = _reverse_geocode_indonesia(lat, lon, timeout=min(5, timeout))

            best_city = geo_city or raw_city
            best_reg = geo_state or raw_reg
            matched = match_city_from_location(cities, best_city, best_reg, lat=lat, lon=lon)
            if matched is None and (raw_city != best_city or raw_reg != best_reg):
                matched = match_city_from_location(cities, raw_city, raw_reg, lat=lat, lon=lon)
            if matched is not None:
                det_info = ", ".join(x for x in (best_city, best_reg) if x)
                return matched, f"Lokasi otomatis ({det_info})"
        except Exception:
            continue
    return None, "Deteksi lokasi gagal (offline), memakai lokasi terakhir"
