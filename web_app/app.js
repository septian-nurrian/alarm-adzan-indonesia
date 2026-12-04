/* Alarm Imsak, Tarhim & Jadwal Adzan Indonesia — Web PWA + Native Android Bridge */
"use strict";

const HARI_ID = ["Minggu", "Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"];
const BULAN_ID = [
  "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
  "Juli", "Agustus", "September", "Oktober", "November", "Desember"
];
const BULAN_SHORT = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];
const DOW_SHORT = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"];

const TARHIM_FILE = "tarhim_yasmara.mp3";
const TARHIM_DURATION_SEC = 2774; // 46 menit 14 detik
const TARHIM_PRAYERS = ["subuh", "dzuhur", "ashar", "maghrib", "isya"];

const CUSTOM_AUDIO_LABEL = "Pilih file MP3/WAV sendiri...";
const SOUND_PRESETS = [
  { label: "Tarhim Yasmara → Adzan Subuh", tarhim: TARHIM_FILE, adzan: "adzan_subuh.mp3" },
  { label: "Tarhim Yasmara → Adzan Umum", tarhim: TARHIM_FILE, adzan: "adzan_umum.mp3" },
  { label: "Tarhim Radio Yasmara saja", tarhim: TARHIM_FILE, adzan: null },
  { label: "Sirine Imsak Masjid", tarhim: null, adzan: "imsak_sirine.mp3" },
  { label: "Nada Lembut Imsak", tarhim: null, adzan: "imsak_nada_lembut.mp3" },
  { label: "Adzan Subuh - Mansour Al-Zahrani", tarhim: null, adzan: "adzan_subuh.mp3" },
  { label: "Adzan Umum - Mishary Alafasy", tarhim: null, adzan: "adzan_umum.mp3" },
  { label: CUSTOM_AUDIO_LABEL, tarhim: null, adzan: "__CUSTOM__" }
];
const IMSAK_PRESETS = [
  "Sirine Imsak Masjid",
  "Nada Lembut Imsak",
  "Tarhim Radio Yasmara saja",
  CUSTOM_AUDIO_LABEL
];
const JUMAT_PRESETS = [
  "Tarhim Yasmara → Adzan Umum",
  "Tarhim Radio Yasmara saja",
  "Adzan Umum - Mishary Alafasy",
  "Adzan Subuh - Mansour Al-Zahrani",
  CUSTOM_AUDIO_LABEL
];
const SOUND_SPEC = Object.fromEntries(SOUND_PRESETS.map((p) => [p.label, p]));

const PRAYER_ITEMS = [
  { id: "imsak", name: "Imsak", icon: "🌙", defaultSound: "Sirine Imsak Masjid" },
  { id: "subuh", name: "Subuh", icon: "🌅", defaultSound: "Tarhim Yasmara → Adzan Subuh" },
  { id: "dzuhur", name: "Dzuhur", icon: "☀", defaultSound: "Tarhim Yasmara → Adzan Umum" },
  { id: "ashar", name: "Ashar", icon: "⛅", defaultSound: "Tarhim Yasmara → Adzan Umum" },
  { id: "maghrib", name: "Maghrib", icon: "🌇", defaultSound: "Tarhim Yasmara → Adzan Umum" },
  { id: "isya", name: "Isya", icon: "🌌", defaultSound: "Tarhim Yasmara → Adzan Umum" }
];
const PRAYER_MAP = Object.fromEntries(PRAYER_ITEMS.map((p) => [p.id, p]));

const PROVINCE_COORDS = {
  "ACEH": [5.5483, 95.3238], "SUMATERA UTARA": [3.5952, 98.6722],
  "SUMATERA BARAT": [-0.9471, 100.4172], "RIAU": [0.5071, 101.4478],
  "KEPULAUAN RIAU": [0.9186, 104.4467], "JAMBI": [-1.6101, 103.6131],
  "SUMATERA SELATAN": [-2.9761, 104.7754], "KEPULAUAN BANGKA BELITUNG": [-2.1316, 106.1169],
  "BENGKULU": [-3.7928, 102.2608], "LAMPUNG": [-5.4292, 105.2610],
  "BANTEN": [-6.1200, 106.1503], "DKI JAKARTA": [-6.2088, 106.8456],
  "JAWA BARAT": [-6.9175, 107.6191], "JAWA TENGAH": [-6.9667, 110.4167],
  "D.I. YOGYAKARTA": [-7.7956, 110.3695], "JAWA TIMUR": [-7.2575, 112.7521],
  "KALIMANTAN BARAT": [-0.0263, 109.3425], "KALIMANTAN TENGAH": [-2.2136, 113.9108],
  "KALIMANTAN SELATAN": [-3.3194, 114.5908], "KALIMANTAN TIMUR": [-0.5022, 117.1536],
  "KALIMANTAN UTARA": [2.8375, 117.3653], "BALI": [-8.6705, 115.2126],
  "NUSA TENGGARA BARAT": [-8.5833, 116.1167], "NUSA TENGGARA TIMUR": [-10.1772, 123.6070],
  "SULAWESI UTARA": [1.4748, 124.8421], "GORONTALO": [0.5435, 123.0568],
  "SULAWESI TENGAH": [-0.8917, 119.8707], "SULAWESI BARAT": [-2.6747, 118.8885],
  "SULAWESI SELATAN": [-5.1477, 119.4327], "SULAWESI TENGGARA": [-3.9985, 122.5130],
  "MALUKU": [-3.6954, 128.1814], "MALUKU UTARA": [0.7893, 127.3756],
  "PAPUA": [-2.5337, 140.7181], "PAPUA BARAT": [-0.8615, 134.0620]
};

const REGION_ALIASES = {
  "aceh": "Aceh", "north sumatra": "Sumatera Utara", "sumatera utara": "Sumatera Utara",
  "west sumatra": "Sumatera Barat", "sumatera barat": "Sumatera Barat", "riau": "Riau",
  "riau islands": "Kepulauan Riau", "kepulauan riau": "Kepulauan Riau", "jambi": "Jambi",
  "south sumatra": "Sumatera Selatan", "sumatera selatan": "Sumatera Selatan",
  "bangka belitung": "Kepulauan Bangka Belitung", "bengkulu": "Bengkulu", "lampung": "Lampung",
  "banten": "Banten", "jakarta": "DKI Jakarta", "dki jakarta": "DKI Jakarta",
  "special capital region of jakarta": "DKI Jakarta", "west java": "Jawa Barat",
  "jawa barat": "Jawa Barat", "central java": "Jawa Tengah", "jawa tengah": "Jawa Tengah",
  "yogyakarta": "D.I. Yogyakarta", "special region of yogyakarta": "D.I. Yogyakarta",
  "d.i. yogyakarta": "D.I. Yogyakarta", "east java": "Jawa Timur", "jawa timur": "Jawa Timur",
  "west kalimantan": "Kalimantan Barat", "kalimantan barat": "Kalimantan Barat",
  "central kalimantan": "Kalimantan Tengah", "kalimantan tengah": "Kalimantan Tengah",
  "south kalimantan": "Kalimantan Selatan", "kalimantan selatan": "Kalimantan Selatan",
  "east kalimantan": "Kalimantan Timur", "kalimantan timur": "Kalimantan Timur",
  "north kalimantan": "Kalimantan Utara", "kalimantan utara": "Kalimantan Utara", "bali": "Bali",
  "west nusa tenggara": "Nusa Tenggara Barat", "nusa tenggara barat": "Nusa Tenggara Barat",
  "east nusa tenggara": "Nusa Tenggara Timur", "nusa tenggara timur": "Nusa Tenggara Timur",
  "north sulawesi": "Sulawesi Utara", "sulawesi utara": "Sulawesi Utara", "gorontalo": "Gorontalo",
  "central sulawesi": "Sulawesi Tengah", "sulawesi tengah": "Sulawesi Tengah",
  "west sulawesi": "Sulawesi Barat", "sulawesi barat": "Sulawesi Barat",
  "south sulawesi": "Sulawesi Selatan", "sulawesi selatan": "Sulawesi Selatan",
  "southeast sulawesi": "Sulawesi Tenggara", "sulawesi tenggara": "Sulawesi Tenggara",
  "maluku": "Maluku", "north maluku": "Maluku Utara", "maluku utara": "Maluku Utara",
  "papua": "Papua", "west papua": "Papua Barat", "papua barat": "Papua Barat"
};

const PROVINCE_CAPITALS = {
  "Aceh": "Banda Aceh", "Sumatera Utara": "Medan", "Sumatera Barat": "Padang", "Riau": "Pekanbaru",
  "Kepulauan Riau": "Tanjungpinang", "Jambi": "Jambi", "Sumatera Selatan": "Palembang",
  "Kepulauan Bangka Belitung": "Pangkal Pinang", "Bengkulu": "Bengkulu", "Lampung": "Bandar Lampung",
  "Banten": "Serang", "DKI Jakarta": "Jakarta", "Jawa Barat": "Bandung", "Jawa Tengah": "Semarang",
  "D.I. Yogyakarta": "Yogyakarta", "Jawa Timur": "Surabaya", "Kalimantan Barat": "Pontianak",
  "Kalimantan Tengah": "Palangka Raya", "Kalimantan Selatan": "Banjarmasin",
  "Kalimantan Timur": "Samarinda", "Kalimantan Utara": "Tanjung Selor", "Bali": "Denpasar",
  "Nusa Tenggara Barat": "Mataram", "Nusa Tenggara Timur": "Kupang", "Sulawesi Utara": "Manado",
  "Gorontalo": "Gorontalo", "Sulawesi Tengah": "Palu", "Sulawesi Barat": "Mamuju",
  "Sulawesi Selatan": "Makassar", "Sulawesi Tenggara": "Kendari", "Maluku": "Ambon",
  "Maluku Utara": "Ternate", "Papua": "Jayapura", "Papua Barat": "Manokwari"
};

const STORAGE_CFG = "alarm_adzan_cfg_v2";
const STORAGE_CACHE = "alarm_adzan_sched_cache_v1";

const isAndroidApp = () => typeof window !== "undefined" && typeof window.AndroidAlarmBridge !== "undefined";

// -------------------- IndexedDB untuk Audio MP3 Custom --------------------
const CustomAudioStore = {
  _db: null,
  async open() {
    if (this._db) return this._db;
    return new Promise((resolve, reject) => {
      const req = indexedDB.open("alarm_adzan_audio_db", 1);
      req.onupgradeneeded = () => req.result.createObjectStore("files");
      req.onsuccess = () => { this._db = req.result; resolve(this._db); };
      req.onerror = () => reject(req.error);
    });
  },
  async put(key, file) {
    const db = await this.open();
    return new Promise((resolve, reject) => {
      const tx = db.transaction("files", "readwrite");
      tx.objectStore("files").put({ name: file.name, blob: file }, key);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  },
  async get(key) {
    const db = await this.open();
    return new Promise((resolve) => {
      const tx = db.transaction("files", "readonly");
      const req = tx.objectStore("files").get(key);
      req.onsuccess = () => resolve(req.result || null);
      req.onerror = () => resolve(null);
    });
  }
};

// -------------------- Helper Waktu & Hisab Offline Kemenag --------------------
function pad2(n) { return String(n).padStart(2, "0"); }

function getCityDateParts(utcOffsetHours) {
  const shifted = new Date(Date.now() + utcOffsetHours * 3600 * 1000);
  return {
    year: shifted.getUTCFullYear(),
    month: shifted.getUTCMonth() + 1,
    day: shifted.getUTCDate(),
    dow: shifted.getUTCDay(),
    hour: shifted.getUTCHours(),
    minute: shifted.getUTCMinutes(),
    second: shifted.getUTCSeconds(),
    dateStr: `${shifted.getUTCFullYear()}-${pad2(shifted.getUTCMonth() + 1)}-${pad2(shifted.getUTCDate())}`,
    hhmm: `${pad2(shifted.getUTCHours())}:${pad2(shifted.getUTCMinutes())}`,
    hhmmss: `${pad2(shifted.getUTCHours())}:${pad2(shifted.getUTCMinutes())}:${pad2(shifted.getUTCSeconds())}`
  };
}

function addDaysToDateStr(dateStr, days) {
  const [y, m, d] = dateStr.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + days));
  return `${dt.getUTCFullYear()}-${pad2(dt.getUTCMonth() + 1)}-${pad2(dt.getUTCDate())}`;
}

function formatDateIndo(dateStr) {
  const [y, m, d] = dateStr.split("-").map(Number);
  const dow = new Date(Date.UTC(y, m - 1, d)).getUTCDay();
  return `${HARI_ID[dow]}, ${pad2(d)} ${BULAN_ID[m]} ${y}`;
}

function formatDateShort(dateStr) {
  const [y, m, d] = dateStr.split("-").map(Number);
  return `${pad2(d)} ${BULAN_SHORT[m]} ${y}`;
}

function isFridayDate(dateStr) {
  if (!dateStr || !dateStr.includes("-")) return false;
  const [y, m, d] = dateStr.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).getUTCDay() === 5;
}

function isJumatSlot(pid, dateStr = "") {
  return pid === "dzuhur" && isFridayDate(dateStr);
}

function getPrayerDisplayName(pid, dateStr = "") {
  if (isJumatSlot(pid, dateStr)) return "Jumat";
  return PRAYER_MAP[pid]?.name || pid;
}

function getEffectiveAlarmCfg(pid, dateStr = "") {
  if (pid === "jumat") return state.config.jumat;
  if (isJumatSlot(pid, dateStr) && state.config?.jumat?.useCustom) {
    return state.config.jumat;
  }
  return state.config.alarms[pid];
}

function tarhimLeadMinutes(pid, dateStr = "") {
  if (pid === "subuh") return 60;
  if (pid === "jumat" || (isJumatSlot(pid, dateStr) && state.config?.jumat?.useCustom)) {
    return Number(state.config?.jumat?.leadMin || 30);
  }
  return 30;
}

function computeTarhimStartHHMM(adzanHHMM, leadMin) {
  if (!adzanHHMM || !adzanHHMM.includes(":")) return "--:--";
  const [hh, mm] = adzanHHMM.split(":").map(Number);
  if (Number.isNaN(hh) || Number.isNaN(mm)) return "--:--";
  const total = ((hh * 60 + mm - leadMin) % 1440 + 1440) % 1440;
  return `${pad2(Math.floor(total / 60))}:${pad2(total % 60)}`;
}

function cityTimeToEpochMs(dateStr, hhmm, utcOffset) {
  const [y, m, d] = dateStr.split("-").map(Number);
  const [hh, mm] = hhmm.split(":").map(Number);
  return Date.UTC(y, m - 1, d, hh, mm, 0) - utcOffset * 3600 * 1000;
}

function calculateOfflineKemenag(city, dateStr) {
  const [y, m, d] = dateStr.split("-").map(Number);
  const provKey = String(city.provinsi || "DKI JAKARTA").toUpperCase().trim();
  const [lat, lon] = PROVINCE_COORDS[provKey] || [-6.2088, 106.8456];
  const tz = Number(city.utc_offset || 7);

  const startOfYear = Date.UTC(y, 0, 1);
  const dayOfYear = Math.floor((Date.UTC(y, m - 1, d) - startOfYear) / 86400000) + 1;
  const gamma = (2 * Math.PI / 365) * (dayOfYear - 0.5);
  const eqtime = 229.18 * (
    0.000075 + 0.001868 * Math.cos(gamma) - 0.032077 * Math.sin(gamma)
    - 0.014615 * Math.cos(2 * gamma) - 0.040849 * Math.sin(2 * gamma)
  );
  const decl = 0.006918 - 0.399912 * Math.cos(gamma) + 0.070257 * Math.sin(gamma)
    - 0.006758 * Math.cos(2 * gamma) + 0.000907 * Math.sin(2 * gamma)
    - 0.002697 * Math.cos(3 * gamma) + 0.001480 * Math.sin(3 * gamma);

  const latRad = lat * Math.PI / 180;
  const noonH = 12 + tz - (lon / 15) - (eqtime / 60);
  const hourAngle = (altDeg) => {
    const altRad = altDeg * Math.PI / 180;
    const cosH = Math.max(-1, Math.min(1,
      (Math.sin(altRad) - Math.sin(latRad) * Math.sin(decl)) / (Math.cos(latRad) * Math.cos(decl))
    ));
    return (Math.acos(cosH) * 180 / Math.PI) / 15;
  };
  const asharAlt = Math.atan(1 / (1 + Math.tan(Math.abs(latRad - decl)))) * 180 / Math.PI;
  const iht = 2 / 60;
  const subuh = noonH - hourAngle(-20) + iht;
  const toHHMM = (h) => {
    const mins = Math.ceil((((h % 24) + 24) % 24) * 60 - 0.2);
    return `${pad2(Math.floor(mins / 60) % 24)}:${pad2(mins % 60)}`;
  };
  return {
    imsak: toHHMM(subuh - 10 / 60),
    subuh: toHHMM(subuh),
    terbit: toHHMM(noonH - hourAngle(-0.833) - 1 / 60),
    dhuha: toHHMM(noonH - hourAngle(4.5)),
    dzuhur: toHHMM(noonH + iht),
    ashar: toHHMM(noonH + hourAngle(asharAlt) + iht),
    maghrib: toHHMM(noonH + hourAngle(-0.833) + iht),
    isya: toHHMM(noonH + hourAngle(-18) + iht)
  };
}

// -------------------- Pencocokan Wilayah Indonesia --------------------
function stripAreaPrefix(name) {
  let s = String(name || "").toLowerCase().trim();
  for (const pfx of ["kota adm. ", "kab. adm. ", "kota ", "kabupaten ", "kab. ", "kab "]) {
    if (s.startsWith(pfx)) { s = s.slice(pfx.length); break; }
  }
  for (const sfx of [" city", " regency", " municipality"]) {
    if (s.endsWith(sfx)) { s = s.slice(0, -sfx.length); break; }
  }
  return s.replace(/-/g, " ").replace(/\s+/g, " ").trim();
}

function nearestProvince(lat, lon) {
  let best = ""; let bestD = Infinity;
  for (const [k, [plat, plon]] of Object.entries(PROVINCE_COORDS)) {
    const d = (lat - plat) ** 2 + (lon - plon) ** 2;
    if (d < bestD) { bestD = d; best = REGION_ALIASES[k.toLowerCase()] || k; }
  }
  return best;
}

function matchCityFromLocation(cities, cityName, regionName = "", lat = null, lon = null) {
  if (!cities.length) return null;
  const normCity = stripAreaPrefix(cityName);
  const normReg = String(regionName || "").toLowerCase().trim();
  let mappedProv = REGION_ALIASES[normReg] || "";
  if (!mappedProv && normReg && !["java", "sumatra", "kalimantan", "sulawesi", "papua"].includes(normReg)) {
    for (const [k, v] of Object.entries(REGION_ALIASES)) {
      if (k.length >= 5 && normReg.includes(k)) { mappedProv = v; break; }
    }
  }
  if (!mappedProv && lat !== null && lon !== null) mappedProv = nearestProvince(lat, lon);

  if (normCity) {
    const pools = [
      mappedProv ? cities.filter((c) => c.provinsi.toLowerCase() === mappedProv.toLowerCase()) : [],
      cities
    ];
    for (const pool of pools) {
      if (!pool.length) continue;
      const exact = pool.filter((c) => stripAreaPrefix(c.kabkota) === normCity);
      if (exact.length) {
        exact.sort((a, b) => (a.kabkota.toLowerCase().startsWith("kota ") ? 0 : 1) - (b.kabkota.toLowerCase().startsWith("kota ") ? 0 : 1));
        return exact[0];
      }
      const partial = pool.filter((c) => {
        const s = stripAreaPrefix(c.kabkota);
        return s.length >= 4 && (s.includes(normCity) || normCity.includes(s));
      });
      if (partial.length) return partial[0];
    }
  }
  if (mappedProv) {
    const provPool = cities.filter((c) => c.provinsi.toLowerCase() === mappedProv.toLowerCase());
    const cap = stripAreaPrefix(PROVINCE_CAPITALS[mappedProv] || "");
    if (cap) {
      const m = provPool.find((c) => stripAreaPrefix(c.kabkota) === cap) || provPool.find((c) => stripAreaPrefix(c.kabkota).includes(cap));
      if (m) return m;
    }
    if (provPool.length) return provPool[0];
  }
  return null;
}

// -------------------- State Aplikasi --------------------
const state = {
  cities: [],
  byProvince: {},
  currentCity: { provinsi: "DKI Jakarta", kabkota: "Kota Jakarta", id_myquran: "1301", zona: "WIB", utc_offset: 7 },
  config: null,
  todaySchedule: null,
  tomorrowSchedule: null,
  loadedDateStr: "",
  scheduleSource: "Memuat jadwal...",
  locationNote: "",
  selectedEventDateStr: "",
  audioEl: typeof Audio !== "undefined" ? new Audio() : null,
  audioUnlocked: false,
  playingKind: "",   // "tarhim" | "alarm" | "test" | ""
  playingPrayer: "",
  tarhimStopMs: 0,
  triggeredAdzan: new Set(),
  triggeredTarhim: new Set(),
  customObjectUrls: {},
  deferredInstallPrompt: null,
  lastNextPid: ""
};

function defaultConfig() {
  const alarms = {};
  for (const p of PRAYER_ITEMS) {
    alarms[p.id] = { enabled: true, soundLabel: p.defaultSound, customName: "" };
  }
  return {
    provinsi: "DKI Jakarta",
    kabkota: "Kota Jakarta",
    volume: 85,
    autoLocation: true,
    muteSchedule: {},
    jumat: {
      useCustom: true,
      enabled: true,
      leadMin: 30,
      soundLabel: "Tarhim Yasmara → Adzan Umum",
      customName: ""
    },
    alarms
  };
}

function loadConfig() {
  const cfg = defaultConfig();
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_CFG) || "null");
    if (saved && typeof saved === "object") {
      for (const k of ["provinsi", "kabkota", "volume", "autoLocation"]) {
        if (k in saved) cfg[k] = saved[k];
      }
      if (saved.muteSchedule && typeof saved.muteSchedule === "object") cfg.muteSchedule = saved.muteSchedule;
      if (saved.jumat && typeof saved.jumat === "object") Object.assign(cfg.jumat, saved.jumat);
      if (saved.alarms && typeof saved.alarms === "object") {
        for (const p of PRAYER_ITEMS) {
          if (saved.alarms[p.id]) Object.assign(cfg.alarms[p.id], saved.alarms[p.id]);
        }
      }
    }
  } catch (_) {}
  return cfg;
}

function saveConfig() {
  try { localStorage.setItem(STORAGE_CFG, JSON.stringify(state.config)); } catch (_) {}
}

// -------------------- Ambil Jadwal Kemenag RI + Cache Bulanan --------------------
function loadSchedCache() {
  try { return JSON.parse(localStorage.getItem(STORAGE_CACHE) || "{}"); } catch (_) { return {}; }
}
function saveSchedCache(cache) {
  try {
    const keys = Object.keys(cache);
    if (keys.length > 24) keys.slice(0, keys.length - 24).forEach((k) => delete cache[k]);
    localStorage.setItem(STORAGE_CACHE, JSON.stringify(cache));
  } catch (_) {}
}

async function fetchScheduleForDate(city, dateStr, forceRefresh = false) {
  const [y, m] = dateStr.split("-").map(Number);
  const key = `${city.provinsi}|${city.kabkota}|${y}-${pad2(m)}`;
  const cache = loadSchedCache();
  if (!forceRefresh && cache[key]?.days?.[dateStr]) {
    return { schedule: cache[key].days[dateStr], source: `${cache[key].source} (Tersimpan Lokal)` };
  }
  // 1. EQuran.id Kemenag RI
  try {
    const r = await fetch("https://equran.id/api/v2/shalat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ provinsi: city.provinsi, kabkota: city.kabkota, bulan: m, tahun: y })
    });
    const j = await r.json();
    const list = j?.data?.jadwal || [];
    if (list.length) {
      const days = {};
      for (const it of list) {
        const ds = it.tanggal_lengkap || `${y}-${pad2(m)}-${pad2(it.tanggal)}`;
        days[ds] = {
          imsak: String(it.imsak || "").slice(0, 5), subuh: String(it.subuh || "").slice(0, 5),
          terbit: String(it.terbit || "").slice(0, 5), dhuha: String(it.dhuha || "").slice(0, 5),
          dzuhur: String(it.dzuhur || "").slice(0, 5), ashar: String(it.ashar || "").slice(0, 5),
          maghrib: String(it.maghrib || "").slice(0, 5), isya: String(it.isya || "").slice(0, 5)
        };
      }
      if (days[dateStr]) {
        cache[key] = { source: "Resmi Kemenag RI (EQuran)", days };
        saveSchedCache(cache);
        return { schedule: days[dateStr], source: "Resmi Kemenag RI (EQuran)" };
      }
    }
  } catch (_) {}

  // 2. Cadangan myQuran v2 Kemenag RI
  if (city.id_myquran) {
    try {
      const r = await fetch(`https://api.myquran.com/v2/sholat/jadwal/${city.id_myquran}/${y}/${pad2(m)}`);
      const j = await r.json();
      const list = j?.data?.jadwal || [];
      if (list.length) {
        const days = {};
        for (const it of list) {
          if (it.date) {
            days[it.date] = {
              imsak: String(it.imsak || "").slice(0, 5), subuh: String(it.subuh || "").slice(0, 5),
              terbit: String(it.terbit || "").slice(0, 5), dhuha: String(it.dhuha || "").slice(0, 5),
              dzuhur: String(it.dzuhur || "").slice(0, 5), ashar: String(it.ashar || "").slice(0, 5),
              maghrib: String(it.maghrib || "").slice(0, 5), isya: String(it.isya || "").slice(0, 5)
            };
          }
        }
        if (days[dateStr]) {
          cache[key] = { source: "Resmi Kemenag RI (myQuran)", days };
          saveSchedCache(cache);
          return { schedule: days[dateStr], source: "Resmi Kemenag RI (myQuran)" };
        }
      }
    } catch (_) {}
  }

  if (cache[key]?.days?.[dateStr]) {
    return { schedule: cache[key].days[dateStr], source: "Cache Lokal Kemenag RI (Offline)" };
  }
  return { schedule: calculateOfflineKemenag(city, dateStr), source: "Hisab Standar Kemenag RI (Offline)" };
}

// -------------------- Deteksi Lokasi Otomatis --------------------
async function reverseGeocodeId(lat, lon) {
  try {
    const r = await fetch(
      `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${lat.toFixed(5)}&lon=${lon.toFixed(5)}&zoom=10&addressdetails=1&accept-language=id`
    );
    const j = await r.json();
    const a = j?.address || {};
    return {
      city: a.city || a.county || a.municipality || a.town || "",
      state: a.state || ""
    };
  } catch (_) {
    return { city: "", state: "" };
  }
}

async function detectCurrentLocation(silent = true) {
  if (!silent) setStatus("📍 Mendeteksi lokasi otomatis di Indonesia...", "#14B8A6");
  // 1. Coba GPS browser/Android jika diizinkan
  const gpsPos = await new Promise((resolve) => {
    if (!navigator.geolocation) return resolve(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => resolve({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
      () => resolve(null),
      { timeout: 5000, maximumAge: 600000 }
    );
  });
  if (gpsPos) {
    const geo = await reverseGeocodeId(gpsPos.lat, gpsPos.lon);
    const m = matchCityFromLocation(state.cities, geo.city, geo.state, gpsPos.lat, gpsPos.lon);
    if (m) return applyDetectedCity(m, `Lokasi GPS (${[geo.city, geo.state].filter(Boolean).join(", ")})`, silent);
  }
  // 2. Fallback IP Geolocation + Nominatim
  for (const url of ["https://ipwho.is/", "https://ipinfo.io/json"]) {
    try {
      const r = await fetch(url);
      const j = await r.json();
      if (j.success === false) continue;
      const cc = String(j.country_code || j.country || "").toUpperCase();
      if (cc && cc !== "ID") continue;
      let lat = j.latitude != null ? Number(j.latitude) : null;
      let lon = j.longitude != null ? Number(j.longitude) : null;
      if (lat === null && typeof j.loc === "string" && j.loc.includes(",")) {
        [lat, lon] = j.loc.split(",").map(Number);
      }
      const geo = (lat !== null && lon !== null) ? await reverseGeocodeId(lat, lon) : { city: "", state: "" };
      const bestCity = geo.city || j.city || "";
      const bestState = geo.state || j.region || "";
      const m = matchCityFromLocation(state.cities, bestCity, bestState, lat, lon)
        || matchCityFromLocation(state.cities, j.city || "", j.region || "", lat, lon);
      if (m) return applyDetectedCity(m, `Lokasi otomatis (${[bestCity, bestState].filter(Boolean).join(", ")})`, silent);
    } catch (_) {}
  }
  if (!silent) setStatus("Deteksi lokasi gagal (offline), memakai wilayah terakhir.");
}

async function applyDetectedCity(city, note, silent) {
  const changed = city.kabkota !== state.currentCity.kabkota || city.provinsi !== state.currentCity.provinsi;
  state.currentCity = city;
  state.locationNote = note;
  state.config.provinsi = city.provinsi;
  state.config.kabkota = city.kabkota;
  saveConfig();
  syncLocationSelectors();
  if (changed || !state.todaySchedule) await refreshSchedule(false);
  else updateHeaderMeta();
  if (!silent) setStatus(`📍 ${note} → ${city.kabkota}, ${city.provinsi}`, "#14B8A6");
}

// -------------------- Sinkronisasi Alarm Native Android (APK) --------------------
function getRowTarhimFile(pid, dateStr = state.loadedDateStr) {
  if (pid !== "jumat" && !TARHIM_PRAYERS.includes(pid)) return null;
  const spec = SOUND_SPEC[getEffectiveAlarmCfg(pid, dateStr).soundLabel];
  return spec?.tarhim || null;
}

function getRowAdzanFile(pid, dateStr = state.loadedDateStr) {
  const label = getEffectiveAlarmCfg(pid, dateStr).soundLabel;
  const spec = SOUND_SPEC[label];
  if (!spec) return pid === "imsak" ? "imsak_sirine.mp3" : (pid === "subuh" ? "adzan_subuh.mp3" : "adzan_umum.mp3");
  if (pid === "imsak" && !spec.adzan && spec.tarhim) return spec.tarhim;
  if (spec.adzan === "__CUSTOM__") return "__CUSTOM__";
  return spec.adzan;
}

function isMutedOn(dateStr, pid) {
  const entry = state.config.muteSchedule?.[dateStr];
  return Boolean(entry && Array.isArray(entry.prayers) && entry.prayers.includes(pid));
}

function syncNativeAndroidAlarms() {
  if (!isAndroidApp() || !state.todaySchedule || !state.loadedDateStr) return;
  const nowMs = Date.now();
  const utc = Number(state.currentCity.utc_offset || 7);
  const events = [];
  const dayPairs = [
    [state.loadedDateStr, state.todaySchedule],
    [addDaysToDateStr(state.loadedDateStr, 1), state.tomorrowSchedule]
  ];

  for (const [dateStr, sched] of dayPairs) {
    if (!sched) continue;
    for (const p of PRAYER_ITEMS) {
      const effCfg = getEffectiveAlarmCfg(p.id, dateStr);
      if (!effCfg.enabled) continue;
      if (isMutedOn(dateStr, p.id)) continue;
      const hhmm = sched[p.id];
      if (!hhmm || !hhmm.includes(":")) continue;

      const displayName = getPrayerDisplayName(p.id, dateStr);
      const adzanMs = cityTimeToEpochMs(dateStr, hhmm, utc);
      const tarhimFile = getRowTarhimFile(p.id, dateStr);
      const adzanFile = getRowAdzanFile(p.id, dateStr);

      // 1. Jadwal mulai Tarhim (-60m Subuh / -30m lainnya / khusus Jumat) + auto-stop tepat jam Adzan
      if (tarhimFile) {
        const leadMs = tarhimLeadMinutes(p.id, dateStr) * 60 * 1000;
        const tarhimStartMs = adzanMs - leadMs;
        if (tarhimStartMs > nowMs - 30000) {
          events.push({
            key: `${dateStr}|tarhim_start|${p.id}`,
            triggerAtMs: Math.max(nowMs + 1500, tarhimStartMs),
            action: "start_tarhim",
            prayerId: p.id,
            prayerName: displayName,
            cityName: `${state.currentCity.kabkota} (${state.currentCity.zona})`,
            hhmm,
            assetFile: tarhimFile,
            volumePct: state.config.volume
          });
        }
        // Jika baris ini "Tarhim saja" (tanpa Adzan, mis. Jumat dengan muadzin langsung), tetap jadwalkan stop tepat jam Adzan
        if (!adzanFile && adzanMs > nowMs) {
          events.push({
            key: `${dateStr}|tarhim_stop|${p.id}`,
            triggerAtMs: adzanMs,
            action: "stop_tarhim",
            prayerId: p.id,
            prayerName: displayName,
            cityName: state.currentCity.kabkota,
            hhmm,
            assetFile: "",
            volumePct: state.config.volume
          });
        }
      }

      // 2. Jadwal Adzan / Imsak tepat pada jamnya (otomatis menghentikan Tarhim lalu putar Adzan)
      if (adzanFile && adzanFile !== "__CUSTOM__" && adzanMs > nowMs - 15000) {
        events.push({
          key: `${dateStr}|alarm|${p.id}`,
          triggerAtMs: Math.max(nowMs + 1500, adzanMs),
          action: "start_alarm",
          prayerId: p.id,
          prayerName: displayName,
          cityName: `${state.currentCity.kabkota} (${state.currentCity.zona})`,
          hhmm,
          assetFile: adzanFile,
          volumePct: state.config.volume
        });
      }
    }
  }
  try {
    window.AndroidAlarmBridge.syncSchedule(JSON.stringify({ events }));
  } catch (_) {}
}

// -------------------- Pemutar Audio (Web + Native Android) --------------------
async function resolveWebAudioSrc(pid, forTarhim = false, dateStr = state.loadedDateStr) {
  if (forTarhim) {
    const f = getRowTarhimFile(pid, dateStr);
    return f ? `./sounds/${f}` : null;
  }
  const f = getRowAdzanFile(pid, dateStr);
  if (!f) return null;
  if (f === "__CUSTOM__") {
    const storeKey = (pid === "jumat" || (isJumatSlot(pid, dateStr) && state.config?.jumat?.useCustom)) ? "jumat" : pid;
    if (state.customObjectUrls[storeKey]) return state.customObjectUrls[storeKey];
    const saved = await CustomAudioStore.get(storeKey);
    if (saved?.blob) {
      const url = URL.createObjectURL(saved.blob);
      state.customObjectUrls[storeKey] = url;
      return url;
    }
    return `./sounds/${pid === "imsak" ? "imsak_sirine.mp3" : (pid === "subuh" ? "adzan_subuh.mp3" : "adzan_umum.mp3")}`;
  }
  return `./sounds/${f}`;
}

async function playAudio(src, { kind = "test", prayerId = "", startSec = 0, nativeAsset = "", label = "" } = {}) {
  stopAudio(false);
  const vol = Math.max(0, Math.min(100, Number(state.config.volume || 85)));

  // Di dalam APK Android, putar suara bawaan lewat native MediaPlayer agar bebas jeda layar
  if (isAndroidApp() && nativeAsset && nativeAsset !== "__CUSTOM__") {
    try {
      window.AndroidAlarmBridge.playAsset(nativeAsset, vol, label || "Alarm Adzan", kind, prayerId, Math.floor(startSec * 1000));
      state.playingKind = kind;
      state.playingPrayer = prayerId;
      updateStopButton(true);
      return true;
    } catch (_) {}
  }

  state.audioEl.src = src;
  state.audioEl.volume = vol / 100;
  state.audioEl.currentTime = startSec;
  try {
    await state.audioEl.play();
    state.audioUnlocked = true;
    hideAudioUnlockIfReady();
    state.playingKind = kind;
    state.playingPrayer = prayerId;
    updateStopButton(true);
    return true;
  } catch (_) {
    setStatus("Klik 'Aktifkan Suara Otomatis' di atas agar browser mengizinkan bunyi alarm.", "#EAB308");
    return false;
  }
}

function stopAudio(resetStatus = true) {
  if (isAndroidApp()) {
    try { window.AndroidAlarmBridge.stopAudio(); } catch (_) {}
  }
  try {
    state.audioEl.pause();
    state.audioEl.currentTime = 0;
  } catch (_) {}
  state.playingKind = "";
  state.playingPrayer = "";
  state.tarhimStopMs = 0;
  updateStopButton(false);
  if (resetStatus) {
    setStatus("Otomatis aktif — Tarhim Subuh -60 mnt (1x), lainnya -30 mnt, sambung Adzan");
  }
}

function prayerSvgIcon(pid) {
  const s = 'width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"';
  if (pid === "imsak")   return `<svg ${s}><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`;
  if (pid === "subuh")   return `<svg ${s}><path d="M12 2v4"/><path d="m4.93 10.93 2.83 2.83"/><path d="M2 18h20"/><path d="M16 18a4 4 0 0 0-8 0"/><path d="m19.07 10.93-2.83 2.83"/></svg>`;
  if (pid === "jumat")   return `<svg ${s}><path d="M12 3c-3 3-6 5.5-6 9v8h12v-8c0-3.5-3-6-6-9Z"/><path d="M12 3V1"/><path d="M10 20v-4a2 2 0 0 1 4 0v4"/><path d="M3 20h18"/></svg>`;
  if (pid === "dzuhur")  return `<svg ${s}><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>`;
  if (pid === "ashar")   return `<svg ${s}><path d="M12 2v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="M20 12h2"/><path d="M13 18H7a4 4 0 0 1-.5-7.97A5.5 5.5 0 0 1 17.5 11a3.5 3.5 0 0 1-4.5 7Z"/></svg>`;
  if (pid === "maghrib") return `<svg ${s}><path d="M12 10V2"/><path d="m4.93 10.93 1.41 1.41"/><path d="M2 18h20"/><path d="M16 18a4 4 0 0 0-8 0"/><path d="m19.07 10.93-2.83 2.83"/></svg>`;
  return `<svg ${s}><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/><path d="M19 3v4"/><path d="M21 5h-4"/></svg>`;
}

function updateStopButton(isPlaying) {
  const stopBtn = document.getElementById("btnStopAudio");
  if (stopBtn) stopBtn.classList.toggle("playing", isPlaying);

  const vizPill = document.getElementById("audioVizPill");
  const vizLabel = document.getElementById("audioVizLabel");
  if (vizPill) vizPill.classList.toggle("is-playing", isPlaying);
  if (vizLabel) {
    if (!isPlaying) {
      vizLabel.textContent = "SIAGA";
    } else if (state.playingKind === "tarhim") {
      vizLabel.textContent = "TARHIM AKTIF";
    } else if (state.playingKind === "alarm") {
      vizLabel.textContent = state.playingPrayer === "imsak" ? "IMSAK AKTIF" : "ADZAN AKTIF";
    } else {
      vizLabel.textContent = "AUDIO AKTIF";
    }
  }

  document.querySelectorAll('.btn-test[data-action="test"]').forEach((btn) => {
    const activeHere = isPlaying && btn.dataset.pid === state.playingPrayer;
    btn.classList.toggle("is-playing", activeHere);
    btn.innerHTML = activeHere
      ? '<span>■</span><span class="test-lbl">Stop</span>'
      : '<span>▶</span><span class="test-lbl">Uji</span>';
  });
}

if (state.audioEl) {
  state.audioEl.addEventListener("ended", () => {
    state.playingKind = "";
    state.playingPrayer = "";
    state.tarhimStopMs = 0;
    updateStopButton(false);
    setStatus("Otomatis aktif — Tarhim Subuh -60 mnt (1x), lainnya -30 mnt, sambung Adzan");
  });
}

// -------------------- UI Rendering --------------------
const $ = (id) => document.getElementById(id);

function setStatus(text, color = "#94A3B8") {
  const el = $("statusBar");
  el.textContent = text;
  el.style.color = color;
}

function updateHeaderMeta() {
  const c = state.currentCity;
  const autoTag = state.config.autoLocation ? " • Otomatis" : "";
  $("cityBanner").textContent = `${c.kabkota}, ${c.provinsi}${autoTag}`;
  if (state.loadedDateStr) $("dateBanner").textContent = formatDateIndo(state.loadedDateStr);
  const note = state.locationNote ? ` • ${state.locationNote}` : "";
  $("sourceBanner").textContent = `Sumber: ${state.scheduleSource}${note}`;
  $("liveZone").textContent = `${c.zona} (UTC+${c.utc_offset})`;
}

function syncLocationSelectors() {
  const c = state.currentCity;
  $("selectProv").value = c.provinsi;
  const provCities = state.byProvince[c.provinsi] || [];
  $("selectCity").innerHTML = provCities.map((x) => `<option value="${x.kabkota}">${x.kabkota}</option>`).join("");
  $("selectCity").value = c.kabkota;
  const btn = $("btnAutoLoc");
  btn.textContent = state.config.autoLocation ? "📍 Otomatis" : "📍 Manual";
  btn.classList.toggle("off", !state.config.autoLocation);
  updateHeaderMeta();
}

function setLocationDrawerOpen(open) {
  const drawer = $("locDrawer");
  const toggle = $("btnToggleLoc");
  if (!drawer || !toggle) return;
  drawer.classList.toggle("hidden", !open);
  toggle.setAttribute("aria-expanded", open ? "true" : "false");
}

function refreshJumatToolbar() {
  const todayStr = state.loadedDateStr || getCityDateParts(state.currentCity.utc_offset).dateStr;
  const badge = $("fridayDayBadge");
  if (badge) badge.classList.toggle("hidden", !isFridayDate(todayStr));

  const btn = $("btnJumatConfig");
  if (!btn || !state.config?.jumat) return;
  const j = state.config.jumat;
  const spec = SOUND_SPEC[j.soundLabel];
  btn.classList.remove("is-silent");
  if (!j.useCustom) {
    btn.textContent = "🕌 Jumat: Ikut Dzuhur ▾";
  } else if (!j.enabled) {
    btn.textContent = "🔇 Jumat: Senyap ▾";
    btn.classList.add("is-silent");
  } else if (spec?.tarhim && spec?.adzan) {
    const leadTxt = Number(j.leadMin) === 60 ? "-1j" : `-${j.leadMin}m`;
    btn.textContent = `🕌 Jumat: ${leadTxt} → Adzan ▾`;
  } else if (spec?.tarhim && !spec?.adzan) {
    const leadTxt = Number(j.leadMin) === 60 ? "-1j" : `-${j.leadMin}m`;
    btn.textContent = `🕌 Jumat: Tarhim ${leadTxt} ▾`;
  } else {
    btn.textContent = "🕌 Jumat: Adzan saja ▾";
  }
}

function openJumatModal() {
  const j = state.config.jumat;
  const optsHtml = JUMAT_PRESETS.map((lbl) => {
    const disp = (lbl === CUSTOM_AUDIO_LABEL && j.customName) ? `📁 ${j.customName}` : lbl;
    return `<option value="${lbl}" ${j.soundLabel === lbl ? "selected" : ""}>${disp}</option>`;
  }).join("");

  openModal(`
    <div class="modal-title">🕌 PENGATURAN KHUSUS ADZAN JUMAT</div>
    <div class="modal-sub">Berlaku otomatis setiap hari Jumat (jam resmi Kemenag sama dengan Dzuhur)</div>

    <label class="mute-all-row">
      <input type="checkbox" id="jumatUseCustomCb" ${j.useCustom ? "checked" : ""} />
      <span>Gunakan pengaturan terpisah khusus Hari Jumat</span>
    </label>

    <label class="mute-all-row" style="margin-bottom:12px;">
      <input type="checkbox" id="jumatEnabledCb" ${j.enabled ? "checked" : ""} />
      <span>Bunyikan alarm otomatis di Hari Jumat (hilangkan centang bila di masjid ada muadzin langsung)</span>
    </label>

    <div id="jumatOptionsWrap">
      <div class="jumat-field">
        <label for="jumatLeadSelect">Mulai Tarhim / Murottal sebelum Jumat:</label>
        <select id="jumatLeadSelect">
          <option value="30" ${Number(j.leadMin) === 30 ? "selected" : ""}>30 menit sebelum masuk Jumat (Standar)</option>
          <option value="45" ${Number(j.leadMin) === 45 ? "selected" : ""}>45 menit sebelum masuk Jumat</option>
          <option value="60" ${Number(j.leadMin) === 60 ? "selected" : ""}>60 menit (1 jam) sebelum masuk Jumat</option>
        </select>
      </div>

      <div class="jumat-field">
        <label for="jumatSoundSelect">Pilihan Suara Khusus Jumat:</label>
        <select id="jumatSoundSelect">${optsHtml}</select>
      </div>
    </div>

    <div class="jumat-hint">
      💡 <b>Tip Masjid:</b> Pilih <b>"Tarhim Radio Yasmara saja"</b> jika ingin Tarhim menyala otomatis lalu berhenti tepat saat masuk waktu Jumat (agar muadzin langsung mengumandangkan Adzan Jumat).
    </div>

    <div class="modal-actions">
      <button class="btn btn-subtle" id="btnJumatTest">▶ Uji Jumat</button>
      <button class="btn btn-gold" id="btnJumatSave">Simpan</button>
    </div>
  `);

  const syncFields = () => {
    const active = $("jumatUseCustomCb").checked && $("jumatEnabledCb").checked;
    $("jumatEnabledCb").disabled = !$("jumatUseCustomCb").checked;
    $("jumatOptionsWrap").style.opacity = active ? "1" : "0.45";
    $("jumatLeadSelect").disabled = !active;
    $("jumatSoundSelect").disabled = !active;
  };
  syncFields();

  $("jumatUseCustomCb").onchange = syncFields;
  $("jumatEnabledCb").onchange = syncFields;

  $("jumatSoundSelect").onchange = (ev) => {
    if (ev.target.value === CUSTOM_AUDIO_LABEL) {
      const inp = $("customAudioInput");
      inp.dataset.pid = "jumat";
      inp.dataset.reopenJumat = "1";
      inp.value = "";
      inp.click();
    }
  };

  $("btnJumatTest").onclick = async () => {
    const chosen = $("jumatSoundSelect").value;
    const prev = j.soundLabel;
    j.soundLabel = chosen;
    const tFile = getRowTarhimFile("jumat");
    const aFile = getRowAdzanFile("jumat");
    if (tFile) {
      const ok = await playAudio(`./sounds/${tFile}`, {
        kind: "test", prayerId: "dzuhur", nativeAsset: tFile, label: "Uji Tarhim Jumat"
      });
      if (ok) setStatus("🔊 Uji Tarhim khusus Hari Jumat sedang diputar", "#38BDF8");
    } else {
      const src = await resolveWebAudioSrc("jumat", false);
      if (src) {
        const ok = await playAudio(src, {
          kind: "test", prayerId: "dzuhur", nativeAsset: aFile || "", label: "Uji Adzan Jumat"
        });
        if (ok) setStatus("🔊 Uji Adzan khusus Hari Jumat sedang diputar", "#60A5FA");
      }
    }
    j.soundLabel = prev;
  };

  $("btnJumatSave").onclick = () => {
    j.useCustom = $("jumatUseCustomCb").checked;
    j.enabled = $("jumatEnabledCb").checked;
    j.leadMin = Number($("jumatLeadSelect").value) || 30;
    const chosen = $("jumatSoundSelect").value;
    if (chosen !== CUSTOM_AUDIO_LABEL || j.customName) {
      j.soundLabel = chosen;
    }
    saveConfig();
    refreshJumatToolbar();
    renderScheduleTable();
    syncNativeAndroidAlarms();
    closeModal();
    if (!j.useCustom) {
      setStatus("✅ Hari Jumat mengikuti pengaturan Dzuhur biasa.", "#34D399");
    } else if (!j.enabled) {
      setStatus("🔇 Pengaturan Jumat disimpan: alarm otomatis senyap setiap hari Jumat.", "#FBBF24");
    } else {
      setStatus(`🕌 Pengaturan Jumat disimpan: Tarhim -${j.leadMin}m (${j.soundLabel})`, "#34D399");
    }
  };
}

function renderScheduleTable() {
  const todayStr = state.loadedDateStr || getCityDateParts(state.currentCity.utc_offset).dateStr;
  refreshJumatToolbar();
  const container = $("scheduleRows");
  container.innerHTML = "";

  for (const p of PRAYER_ITEMS) {
    const isJumatRow = isJumatSlot(p.id, todayStr);
    const displayName = getPrayerDisplayName(p.id, todayStr);
    const pCfg = getEffectiveAlarmCfg(p.id, todayStr);
    const hhmm = state.todaySchedule?.[p.id] || "--:--";
    const tarhimFile = getRowTarhimFile(p.id, todayStr);
    const mutedToday = isMutedOn(todayStr, p.id);
    const lead = tarhimLeadMinutes(p.id, todayStr);
    const tarhimTxt = tarhimFile
      ? `${computeTarhimStartHHMM(hhmm, lead)} (${lead === 60 ? "-1j" : `-${lead}m`})`
      : "—";

    const row = document.createElement("div");
    row.className = "prayer-row";
    row.dataset.pid = p.id;

    let alarmClass = "off", alarmTxt = "○ MATI";
    if (mutedToday && pCfg.enabled) { alarmClass = "acara"; alarmTxt = "🔇 ACARA"; }
    else if (pCfg.enabled) { alarmClass = "on"; alarmTxt = "● AKTIF"; }

    const presets = p.id === "imsak"
      ? IMSAK_PRESETS
      : (isJumatRow && state.config.jumat.useCustom ? JUMAT_PRESETS : SOUND_PRESETS.map((x) => x.label));
    const optsHtml = presets.map((lbl) => {
      const disp = (lbl === CUSTOM_AUDIO_LABEL && pCfg.customName) ? `📁 ${pCfg.customName}` : lbl;
      return `<option value="${lbl}" ${pCfg.soundLabel === lbl ? "selected" : ""}>${disp}</option>`;
    }).join("");

    const iconKey = isJumatRow ? "jumat" : p.id;
    const jumatBadge = (isJumatRow && state.config.jumat.useCustom)
      ? `<span class="jumat-tag" data-action="jumat-cfg" title="Ubah pengaturan khusus Jumat">Khusus</span>`
      : "";

    row.innerHTML = `
      <div class="p-name">
        <span class="p-icon-wrap" aria-hidden="true">${prayerSvgIcon(iconKey)}</span>
        <span class="p-name-text"><span>${displayName}</span>${jumatBadge}<span class="next-pill">Selanjutnya</span></span>
      </div>
      <div class="p-tarhim ${(!tarhimFile || !pCfg.enabled || mutedToday) ? "dim" : ""}">${tarhimTxt}</div>
      <div class="p-time ${p.id === "imsak" ? "imsak" : ""}">${hhmm}</div>
      <div class="p-alarm-cell"><button class="btn-alarm ${alarmClass}" data-action="toggle" aria-label="Alarm ${displayName}: ${alarmTxt}" title="Alarm ${displayName}: ${alarmTxt}">${alarmTxt}</button></div>
      <div class="p-sound-cell"><select data-action="sound">${optsHtml}</select></div>
      <div class="p-test-cell"><button class="btn btn-test" data-action="test" data-pid="${p.id}" aria-label="Uji suara ${displayName}"><span>▶</span><span class="test-lbl">Uji</span></button></div>
    `;

    const jumatTagEl = row.querySelector('[data-action="jumat-cfg"]');
    if (jumatTagEl) jumatTagEl.addEventListener("click", openJumatModal);

    row.querySelector('[data-action="toggle"]').addEventListener("click", () => {
      if (isMutedOn(todayStr, p.id)) {
        state.selectedEventDateStr = todayStr;
        openMuteModal();
        return;
      }
      pCfg.enabled = !pCfg.enabled;
      saveConfig();
      if (!pCfg.enabled && state.playingPrayer === p.id) stopAudio();
      renderScheduleTable();
      syncNativeAndroidAlarms();
    });

    row.querySelector('[data-action="sound"]').addEventListener("change", (ev) => {
      const chosen = ev.target.value;
      if (chosen === CUSTOM_AUDIO_LABEL) {
        const inp = $("customAudioInput");
        inp.dataset.pid = (isJumatRow && state.config.jumat.useCustom) ? "jumat" : p.id;
        inp.dataset.reopenJumat = "";
        inp.value = "";
        inp.click();
        return;
      }
      pCfg.soundLabel = chosen;
      saveConfig();
      renderScheduleTable();
      syncNativeAndroidAlarms();
    });

    row.querySelector('[data-action="test"]').addEventListener("click", async () => {
      if (state.playingKind && state.playingPrayer === p.id) {
        stopAudio();
        return;
      }
      const tFile = getRowTarhimFile(p.id, todayStr);
      const aFile = getRowAdzanFile(p.id, todayStr);
      if (tFile) {
        const ok = await playAudio(`./sounds/${tFile}`, {
          kind: "test", prayerId: p.id, nativeAsset: tFile, label: `Uji Tarhim ${displayName}`
        });
        if (ok) setStatus(`🔊 Uji Tarhim ${displayName} (saat jadwal asli otomatis sambung ke Adzan)`, "#38BDF8");
      } else {
        const src = await resolveWebAudioSrc(p.id, false, todayStr);
        if (!src) return;
        const ok = await playAudio(src, {
          kind: "test", prayerId: p.id, nativeAsset: aFile || "", label: `Uji ${displayName}`
        });
        if (ok) setStatus(`🔊 Memutar uji suara ${displayName}`, "#60A5FA");
      }
    });

    container.appendChild(row);
  }
  state.lastNextPid = "";
  updateStopButton(Boolean(state.playingKind));
}

// -------------------- Kotak 1, 2, 3: Jadwal Acara --------------------
function cleanupPastMuteDates(todayStr) {
  let changed = false;
  for (const dStr of Object.keys(state.config.muteSchedule || {})) {
    const entry = state.config.muteSchedule[dStr];
    if (dStr < todayStr || !entry?.prayers?.length) {
      delete state.config.muteSchedule[dStr];
      changed = true;
    }
  }
  if (changed) saveConfig();
}

function setMuteForDate(dateStr, prayers, note = "") {
  const clean = PRAYER_ITEMS.map((p) => p.id).filter((id) => prayers.includes(id));
  if (clean.length) state.config.muteSchedule[dateStr] = { prayers: clean, note: note.trim() };
  else delete state.config.muteSchedule[dateStr];
  saveConfig();

  const todayStr = getCityDateParts(state.currentCity.utc_offset).dateStr;
  if (dateStr === todayStr && state.playingPrayer && clean.includes(state.playingPrayer)) {
    stopAudio(false);
  }
  refreshEventBoxes();
  renderScheduleTable();
  syncNativeAndroidAlarms();

  if (clean.length) {
    const lbl = clean.length >= PRAYER_ITEMS.length
      ? "Semua Waktu"
      : clean.map((id) => getPrayerDisplayName(id, dateStr)).join(", ");
    setStatus(`🔕 Jadwal acara disimpan: ${formatDateShort(dateStr)} (${lbl} dimatikan)`, "#EAB308");
  } else {
    setStatus(`✅ Alarm pada ${formatDateShort(dateStr)} kembali normal`, "#10B981");
  }
}

function refreshEventBoxes() {
  const todayStr = getCityDateParts(state.currentCity.utc_offset).dateStr;
  if (!state.selectedEventDateStr || state.selectedEventDateStr < todayStr) state.selectedEventDateStr = todayStr;
  const ms = state.config.muteSchedule || {};
  const selPrayers = ms[state.selectedEventDateStr]?.prayers || [];

  const b1 = $("btnEvtDate");
  b1.textContent = `📅 ${formatDateShort(state.selectedEventDateStr)} ▾`;
  b1.className = `evt-btn ${selPrayers.length ? "is-muted" : ""}`;

  const b2 = $("btnEvtPrayers");
  if (!selPrayers.length) { b2.textContent = "Semua Aktif ▾"; b2.className = "evt-btn"; }
  else if (selPrayers.length >= PRAYER_ITEMS.length) { b2.textContent = "🔕 Seharian ▾"; b2.className = "evt-btn is-muted"; }
  else if (selPrayers.length === 1) { b2.textContent = `🔕 ${getPrayerDisplayName(selPrayers[0], state.selectedEventDateStr)} ▾`; b2.className = "evt-btn is-muted"; }
  else { b2.textContent = `🔕 ${selPrayers.length} Waktu ▾`; b2.className = "evt-btn is-muted"; }

  const activeDates = Object.keys(ms).filter((k) => ms[k]?.prayers?.length);
  const todayMuted = Boolean(ms[todayStr]?.prayers?.length);
  const b3 = $("btnEvtList");
  if (todayMuted) { b3.textContent = `🔇 Hari Ini (${activeDates.length})`; b3.className = "evt-btn is-muted"; }
  else if (activeDates.length) { b3.textContent = `📋 ${activeDates.length} Terjadwal`; b3.className = "evt-btn has-events"; }
  else { b3.textContent = "📋 0 Acara"; b3.className = "evt-btn"; }
}

function openModal(html) {
  $("modalContent").innerHTML = html;
  $("modalBackdrop").classList.remove("hidden");
}
function closeModal() {
  $("modalBackdrop").classList.add("hidden");
}

function openCalendarModal() {
  const todayStr = getCityDateParts(state.currentCity.utc_offset).dateStr;
  let [vy, vm] = state.selectedEventDateStr.split("-").map(Number);

  const render = () => {
    const ms = state.config.muteSchedule || {};
    const firstDow = (new Date(Date.UTC(vy, vm - 1, 1)).getUTCDay() + 6) % 7; // 0=Senin
    const daysInMonth = new Date(Date.UTC(vy, vm, 0)).getUTCDate();
    const prevMonthDays = new Date(Date.UTC(vy, vm - 1, 0)).getUTCDate();

    let cells = DOW_SHORT.map((d, i) => `<div class="cal-dow ${i === 6 ? "sun" : ""}">${d}</div>`).join("");
    for (let i = 0; i < firstDow; i++) {
      cells += `<button class="cal-day out" disabled>${prevMonthDays - firstDow + 1 + i}</button>`;
    }
    for (let d = 1; d <= daysInMonth; d++) {
      const ds = `${vy}-${pad2(vm)}-${pad2(d)}`;
      const isSel = ds === state.selectedEventDateStr;
      const isToday = ds === todayStr;
      const isMuted = Boolean(ms[ds]?.prayers?.length);
      const cls = isSel ? "selected" : (isMuted ? "muted" : (isToday ? "today" : ""));
      cells += `<button class="cal-day ${cls}" data-date="${ds}">${d}${isMuted && !isSel ? "•" : ""}</button>`;
    }
    openModal(`
      <div class="cal-nav">
        <div>
          <button class="btn btn-sm btn-subtle" id="calPrevY">«</button>
          <button class="btn btn-sm btn-subtle" id="calPrevM">‹</button>
        </div>
        <div class="cal-ym">${BULAN_ID[vm]} ${vy}</div>
        <div>
          <button class="btn btn-sm btn-subtle" id="calNextM">›</button>
          <button class="btn btn-sm btn-subtle" id="calNextY">»</button>
        </div>
      </div>
      <div class="cal-grid">${cells}</div>
      <div class="cal-footer">
        <span>● Oranye = ada waktu dimatikan</span>
        <button class="btn btn-sm btn-subtle" id="calToday">Hari Ini</button>
      </div>
    `);
    $("calPrevY").onclick = () => { vy = Math.max(2024, vy - 1); render(); };
    $("calNextY").onclick = () => { vy = Math.min(2040, vy + 1); render(); };
    $("calPrevM").onclick = () => { vm -= 1; if (vm < 1) { vm = 12; vy -= 1; } render(); };
    $("calNextM").onclick = () => { vm += 1; if (vm > 12) { vm = 1; vy += 1; } render(); };
    $("calToday").onclick = () => { state.selectedEventDateStr = todayStr; refreshEventBoxes(); openMuteModal(); };
    document.querySelectorAll(".cal-day[data-date]").forEach((btn) => {
      btn.onclick = () => {
        state.selectedEventDateStr = btn.dataset.date;
        refreshEventBoxes();
        openMuteModal();
      };
    });
  };
  render();
}

function openMuteModal() {
  const ds = state.selectedEventDateStr;
  const entry = state.config.muteSchedule?.[ds] || { prayers: [], note: "" };
  const allChecked = entry.prayers.length >= PRAYER_ITEMS.length;
  const checks = PRAYER_ITEMS.map((p) => {
    const isJumat = isJumatSlot(p.id, ds);
    const lbl = getPrayerDisplayName(p.id, ds);
    const ic = isJumat ? "🕌" : p.icon;
    return `
      <label class="mute-check-item">
        <input type="checkbox" class="mute-cb" value="${p.id}" ${entry.prayers.includes(p.id) ? "checked" : ""} />
        <span>${ic} ${lbl}</span>
      </label>
    `;
  }).join("");

  openModal(`
    <div class="modal-title">🔕 MATIKAN BUNYI KARENA ACARA</div>
    <div class="modal-sub">${formatDateIndo(ds)}</div>
    <label class="mute-all-row">
      <input type="checkbox" id="muteAllCb" ${allChecked ? "checked" : ""} />
      <span>Matikan SEMUA waktu seharian (Imsak s/d Isya)</span>
    </label>
    <div class="mute-checks">${checks}</div>
    <label style="font-size:0.8rem;color:#94A3B8;display:block;margin-bottom:4px;">Catatan acara (opsional):</label>
    <input type="text" id="muteNoteInput" value="${(entry.note || "").replace(/"/g, "&quot;")}" placeholder="Mis. Pengajian / Rapat" />
    <div class="modal-actions">
      <button class="btn btn-stop" id="btnMuteClear">Hapus / Normal</button>
      <button class="btn btn-gold" id="btnMuteSave">Simpan</button>
    </div>
  `);

  const allCb = $("muteAllCb");
  const cbs = [...document.querySelectorAll(".mute-cb")];
  allCb.onchange = () => cbs.forEach((c) => { c.checked = allCb.checked; });
  cbs.forEach((c) => { c.onchange = () => { allCb.checked = cbs.every((x) => x.checked); }; });
  $("btnMuteClear").onclick = () => { setMuteForDate(ds, [], ""); closeModal(); };
  $("btnMuteSave").onclick = () => {
    setMuteForDate(ds, cbs.filter((c) => c.checked).map((c) => c.value), $("muteNoteInput").value);
    closeModal();
  };
}

function openEventListModal() {
  const todayStr = getCityDateParts(state.currentCity.utc_offset).dateStr;
  const ms = state.config.muteSchedule || {};
  const todayAllMuted = (ms[todayStr]?.prayers?.length || 0) >= PRAYER_ITEMS.length;
  const entries = Object.entries(ms).filter(([, v]) => v?.prayers?.length).sort(([a], [b]) => a.localeCompare(b));

  const listHtml = entries.length
    ? entries.map(([ds, info]) => {
        const w = info.prayers.length >= PRAYER_ITEMS.length
          ? "Semua Waktu (Seharian)"
          : info.prayers.map((id) => getPrayerDisplayName(id, ds)).join(", ");
        const note = info.note ? ` • ${info.note}` : "";
        return `
          <div class="evt-list-item">
            <div class="evt-list-meta">
              <div><strong>📅 ${formatDateIndo(ds)}${ds === todayStr ? " (HARI INI)" : ""}</strong></div>
              <div class="evt-list-prayers">🔕 ${w}${note}</div>
            </div>
            <div class="evt-list-btns">
              <button class="btn btn-sm btn-subtle" data-edit="${ds}">Ubah</button>
              <button class="btn btn-sm btn-stop" data-del="${ds}">Hapus</button>
            </div>
          </div>`;
      }).join("")
    : `<div class="evt-empty">
         Belum ada tanggal acara yang dimatikan.<br/>Pilih tanggal di <b>Kotak 1</b> lalu pilih waktu di <b>Kotak 2</b>.
       </div>`;

  openModal(`
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:12px;">
      <div class="modal-title" style="margin:0;">📋 DAFTAR ACARA</div>
      <button class="btn btn-sm ${todayAllMuted ? "btn-teal" : "btn-gold"}" id="btnQuickToday">
        ${todayAllMuted ? "🔊 Aktifkan Hari Ini" : "🔇 Senyap Hari Ini"}
      </button>
    </div>
    <div>${listHtml}</div>
    <div style="font-size:0.76rem;color:#64748B;margin-top:10px;">
      Tanggal acara yang lewat dibersihkan otomatis dan besoknya alarm kembali normal.
    </div>
  `);

  $("btnQuickToday").onclick = () => {
    state.selectedEventDateStr = todayStr;
    if (todayAllMuted) setMuteForDate(todayStr, [], "");
    else setMuteForDate(todayStr, PRAYER_ITEMS.map((p) => p.id), "Senyap hari ini");
    closeModal();
  };
  document.querySelectorAll("[data-edit]").forEach((b) => {
    b.onclick = () => { state.selectedEventDateStr = b.dataset.edit; refreshEventBoxes(); openMuteModal(); };
  });
  document.querySelectorAll("[data-del]").forEach((b) => {
    b.onclick = () => { setMuteForDate(b.dataset.del, [], ""); openEventListModal(); };
  });
}

function showAlarmPopup(p, hhmm, isJumat = false) {
  const titleName = isJumat ? "SHOLAT JUMAT" : p.name.toUpperCase();
  const icon = isJumat ? "🕌" : p.icon;
  const msg = p.id === "imsak"
    ? "Sebentar lagi masuk waktu Subuh. Segera selesaikan sahur dan bersiap beribadah."
    : isJumat
      ? "Waktu Sholat Jumat telah masuk. Segera bergegas menuju masjid dan perbanyak shalawat."
      : p.id === "maghrib"
        ? "Selamat berbuka puasa & menunaikan Sholat Maghrib.<br/><em>“Dzahabazh zhama’u wabtallatil ‘uruuqu wa tsabatal ajru insyaa Allah.”</em>"
        : p.id === "subuh"
          ? "Ash-shalaatu khairum minan-nauum. Selamat menunaikan Sholat Subuh."
          : `Selamat menunaikan Sholat ${p.name} tepat pada waktunya.`;
  openModal(`
    <div style="text-align:center;">
      <div class="modal-title" style="font-size:1.2rem;">${icon} ${p.id === "imsak" ? "PERINGATAN WAKTU IMSAK" : `WAKTU ${titleName} TELAH TIBA`}</div>
      <div class="modal-sub">${state.currentCity.kabkota} • ${hhmm} ${state.currentCity.zona}</div>
      <p style="color:#94A3B8;font-size:0.92rem;margin-bottom:16px;">${msg}</p>
      <button class="btn btn-stop playing" id="btnPopupStop" style="width:100%;padding:12px;">⏹ MATIKAN SUARA ALARM</button>
    </div>
  `);
  $("btnPopupStop").onclick = () => { stopAudio(); closeModal(); };
}

// -------------------- Detak Jam & Penjadwal Web --------------------
async function refreshSchedule(forceOnline = false) {
  const parts = getCityDateParts(state.currentCity.utc_offset);
  const todayStr = parts.dateStr;
  const tomorrowStr = addDaysToDateStr(todayStr, 1);
  state.scheduleSource = "Memuat jadwal Kemenag RI...";
  updateHeaderMeta();

  const [resToday, resTmrw] = await Promise.all([
    fetchScheduleForDate(state.currentCity, todayStr, forceOnline),
    fetchScheduleForDate(state.currentCity, tomorrowStr, false)
  ]);
  state.loadedDateStr = todayStr;
  state.todaySchedule = resToday.schedule;
  state.tomorrowSchedule = resTmrw.schedule;
  state.scheduleSource = resToday.source;
  cleanupPastMuteDates(todayStr);

  $("terbitDhuha").textContent = `Terbit ${resToday.schedule.terbit || "--:--"} • Dhuha ${resToday.schedule.dhuha || "--:--"}`;
  updateHeaderMeta();
  refreshEventBoxes();
  renderScheduleTable();
  syncNativeAndroidAlarms();
}

function tick() {
  const utc = Number(state.currentCity.utc_offset || 7);
  const nowParts = getCityDateParts(utc);
  const nowMs = Date.now();

  $("liveClock").textContent = nowParts.hhmmss;
  if (state.loadedDateStr && nowParts.dateStr !== state.loadedDateStr) {
    state.loadedDateStr = nowParts.dateStr;
    refreshSchedule(false);
    return;
  }
  if (!state.todaySchedule) return;

  const cityKey = `${state.currentCity.provinsi}|${state.currentCity.kabkota}`;

  // Jika di browser Web (non-APK), jalankan penjadwal audio langsung di JS
  // (Di dalam APK Android, AlarmManager native yang memegang jadwal background walau layar mati)
  if (!isAndroidApp()) {
    // 1. PRIORITAS UTAMA: Hentikan Tarhim tepat saat jam Adzan tiba
    if (state.playingKind === "tarhim" && state.tarhimStopMs > 0 && nowMs >= state.tarhimStopMs) {
      const pname = getPrayerDisplayName(state.playingPrayer, nowParts.dateStr);
      stopAudio(false);
      setStatus(`⏹ Tarhim otomatis berhenti — Waktu ${pname} tiba`);
    }

    // 2. Pemicu Adzan / Imsak tepat pada menitnya
    for (const p of PRAYER_ITEMS) {
      const hhmm = state.todaySchedule[p.id];
      if (!hhmm || hhmm !== nowParts.hhmm) continue;
      if (TARHIM_PRAYERS.includes(p.id)) {
        state.triggeredTarhim.add(`${cityKey}|${nowParts.dateStr}|tarhim|${p.id}|${hhmm}`);
      }
      const effCfg = getEffectiveAlarmCfg(p.id, nowParts.dateStr);
      if (!effCfg.enabled || isMutedOn(nowParts.dateStr, p.id)) continue;
      const aFile = getRowAdzanFile(p.id, nowParts.dateStr);
      if (!aFile) continue;
      const aKey = `${cityKey}|${nowParts.dateStr}|${p.id}|${hhmm}`;
      if (!state.triggeredAdzan.has(aKey)) {
        state.triggeredAdzan.add(aKey);
        const isJumat = isJumatSlot(p.id, nowParts.dateStr);
        const dName = getPrayerDisplayName(p.id, nowParts.dateStr);
        resolveWebAudioSrc(p.id, false, nowParts.dateStr).then((src) => {
          if (src) {
            playAudio(src, { kind: "alarm", prayerId: p.id, label: `Alarm ${dName}` });
            setStatus(`🔔 ALARM ${dName.toUpperCase()} BERBUNYI (${hhmm})`, "#EAB308");
            showAlarmPopup(p, hhmm, isJumat);
          }
        });
      }
    }

    // 3. Pemicu Tarhim pra-Adzan (-60m Subuh 1x, -30m lainnya / khusus Jumat)
    for (const pid of TARHIM_PRAYERS) {
      const effCfg = getEffectiveAlarmCfg(pid, nowParts.dateStr);
      if (!effCfg.enabled || isMutedOn(nowParts.dateStr, pid)) continue;
      const tFile = getRowTarhimFile(pid, nowParts.dateStr);
      if (!tFile) continue;
      const hhmm = state.todaySchedule[pid];
      if (!hhmm || !hhmm.includes(":")) continue;
      const tKey = `${cityKey}|${nowParts.dateStr}|tarhim|${pid}|${hhmm}`;
      if (state.triggeredTarhim.has(tKey)) continue;

      const adzanMs = cityTimeToEpochMs(nowParts.dateStr, hhmm, utc);
      const startMs = adzanMs - tarhimLeadMinutes(pid, nowParts.dateStr) * 60 * 1000;
      if (nowMs >= startMs && nowMs < adzanMs) {
        if (state.playingKind === "alarm") continue;
        const elapsedSec = (nowMs - startMs) / 1000;
        if (elapsedSec > 60 && elapsedSec >= TARHIM_DURATION_SEC - 5) {
          state.triggeredTarhim.add(tKey);
          continue;
        }
        state.triggeredTarhim.add(tKey);
        state.tarhimStopMs = adzanMs;
        const dName = getPrayerDisplayName(pid, nowParts.dateStr);
        playAudio(`./sounds/${tFile}`, {
          kind: "tarhim", prayerId: pid, startSec: elapsedSec <= 60 ? 0 : elapsedSec
        }).then((ok) => {
          if (ok) {
            const lanjut = getRowAdzanFile(pid, nowParts.dateStr) ? " lalu sambung Adzan" : "";
            setStatus(`🎵 Tarhim Pra-${dName} menyala — berhenti jam ${hhmm}${lanjut}`, "#38BDF8");
          }
        });
        break;
      }
    }
  }

  // 4. Hitung waktu berikutnya & sorot baris
  let nextPid = null, nextName = "", targetMs = 0;
  for (const p of PRAYER_ITEMS) {
    const hhmm = state.todaySchedule[p.id];
    if (!hhmm || !hhmm.includes(":")) continue;
    const ms = cityTimeToEpochMs(nowParts.dateStr, hhmm, utc);
    if (ms > nowMs) {
      nextPid = p.id;
      nextName = getPrayerDisplayName(p.id, nowParts.dateStr);
      targetMs = ms;
      break;
    }
  }
  if (!targetMs) {
    const imsakTmrw = state.tomorrowSchedule?.imsak || state.todaySchedule.imsak || "04:15";
    nextPid = "imsak"; nextName = "Imsak (besok)";
    targetMs = cityTimeToEpochMs(addDaysToDateStr(nowParts.dateStr, 1), imsakTmrw, utc);
  }
  const remSec = Math.max(0, Math.floor((targetMs - nowMs) / 1000));
  $("nextTitle").textContent = `MENUJU ${nextName.toUpperCase()}`;
  $("nextCountdown").textContent = `${pad2(Math.floor(remSec / 3600))}:${pad2(Math.floor((remSec % 3600) / 60))}:${pad2(remSec % 60)}`;

  if (nextPid !== state.lastNextPid) {
    state.lastNextPid = nextPid;
    document.querySelectorAll(".prayer-row").forEach((r) => {
      r.classList.toggle("is-next", r.dataset.pid === nextPid);
    });
  }
}

function hideAudioUnlockIfReady() {
  if (state.audioUnlocked) {
    $("btnUnlockAudio").classList.add("hidden");
    if (!isAndroidApp()) {
      $("topBannerText").textContent = "✅ Suara otomatis aktif — ingin pasang versi aplikasi Android?";
    }
  }
  const btnApk = $("btnDownloadApk");
  const anyVisible = !$("btnUnlockAudio").classList.contains("hidden")
    || (btnApk && !btnApk.classList.contains("hidden"))
    || !$("btnInstallPwa").classList.contains("hidden")
    || !$("btnAndroidPerm").classList.contains("hidden");
  if (!anyVisible && !isAndroidApp()) $("topBanner").classList.add("hidden");
}

function setupTopBanner() {
  const banner = $("topBanner");
  const txt = $("topBannerText");
  const btnApk = $("btnDownloadApk");
  if (isAndroidApp()) {
    banner.classList.remove("hidden");
    txt.textContent = "✅ Mode APK aktif — alarm tetap berjalan walau HP terkunci.";
    if (btnApk) btnApk.classList.add("hidden");
    $("btnAndroidPerm").classList.remove("hidden");
    $("btnAndroidPerm").onclick = () => {
      try { window.AndroidAlarmBridge.openAlarmPermissions(); } catch (_) {}
    };
  } else {
    banner.classList.remove("hidden");
    txt.textContent = "🔔 Aktifkan izin suara agar alarm otomatis berbunyi.";
    $("btnUnlockAudio").classList.remove("hidden");
    if (btnApk) {
      btnApk.classList.remove("hidden");
      btnApk.onclick = () => {
        setStatus("📥 Mengunduh AlarmAdzanIndonesia.apk... Setelah selesai, ketuk file untuk Install di HP Android.", "#34D399");
      };
    }
    $("btnUnlockAudio").onclick = async () => {
      try {
        state.audioEl.src = "./sounds/imsak_nada_lembut.mp3";
        state.audioEl.volume = 0.01;
        await state.audioEl.play();
        state.audioEl.pause();
        state.audioEl.currentTime = 0;
        state.audioUnlocked = true;
        hideAudioUnlockIfReady();
        setStatus("✅ Suara alarm otomatis aktif di browser!", "#10B981");
        if ("wakeLock" in navigator) navigator.wakeLock.request("screen").catch(() => {});
      } catch (_) {}
    };
  }
}

// -------------------- Inisialisasi --------------------
async function init() {
  state.config = loadConfig();
  $("volumeSlider").value = state.config.volume;
  $("volumePct").textContent = `${state.config.volume}%`;
  setupTopBanner();

  // Muat daftar 517 kota Indonesia
  try {
    const r = await fetch("./data/kota_indonesia.json");
    state.cities = await r.json();
  } catch (_) {
    state.cities = [state.currentCity];
  }
  for (const c of state.cities) {
    if (!state.byProvince[c.provinsi]) state.byProvince[c.provinsi] = [];
    state.byProvince[c.provinsi].push(c);
  }
  const provs = Object.keys(state.byProvince).sort();
  $("selectProv").innerHTML = provs.map((p) => `<option value="${p}">${p}</option>`).join("");
  $("cityDatalist").innerHTML = state.cities
    .map((c) => `<option value="${c.kabkota} — ${c.provinsi} (${c.zona})"></option>`).join("");

  state.currentCity = state.cities.find(
    (c) => c.provinsi.toLowerCase() === state.config.provinsi.toLowerCase()
      && c.kabkota.toLowerCase() === state.config.kabkota.toLowerCase()
  ) || state.cities[0];

  syncLocationSelectors();
  state.selectedEventDateStr = getCityDateParts(state.currentCity.utc_offset).dateStr;
  refreshEventBoxes();

  // Event listeners
  $("btnEvtDate").onclick = openCalendarModal;
  $("btnEvtPrayers").onclick = openMuteModal;
  $("btnEvtList").onclick = openEventListModal;
  document.querySelectorAll(".evt-box[data-trigger]").forEach((box) => {
    box.addEventListener("click", (e) => {
      if (e.target.closest("button")) return;
      const targetBtn = $(box.dataset.trigger);
      if (targetBtn) targetBtn.click();
    });
  });

  const btnJumat = $("btnJumatConfig");
  if (btnJumat) btnJumat.onclick = openJumatModal;
  const btnToggleLoc = $("btnToggleLoc");
  if (btnToggleLoc) {
    btnToggleLoc.onclick = () => {
      const isOpen = !$("locDrawer").classList.contains("hidden");
      setLocationDrawerOpen(!isOpen);
    };
  }
  const btnCloseLoc = $("btnCloseLoc");
  if (btnCloseLoc) btnCloseLoc.onclick = () => setLocationDrawerOpen(false);
  $("modalBackdrop").onclick = (e) => { if (e.target === $("modalBackdrop")) closeModal(); };

  $("btnAutoLoc").onclick = () => {
    state.config.autoLocation = !state.config.autoLocation;
    saveConfig();
    syncLocationSelectors();
    if (state.config.autoLocation) detectCurrentLocation(false);
  };

  $("searchCity").addEventListener("change", () => {
    const val = $("searchCity").value.trim().toLowerCase();
    const found = state.cities.find(
      (c) => `${c.kabkota} — ${c.provinsi} (${c.zona})`.toLowerCase() === val
        || c.kabkota.toLowerCase() === val
    );
    if (found) {
      state.config.autoLocation = false;
      state.currentCity = found;
      state.locationNote = "";
      state.config.provinsi = found.provinsi;
      state.config.kabkota = found.kabkota;
      saveConfig();
      syncLocationSelectors();
      setLocationDrawerOpen(false);
      refreshSchedule(false);
    }
  });

  $("selectProv").addEventListener("change", () => {
    const list = state.byProvince[$("selectProv").value] || [];
    if (list.length) {
      state.config.autoLocation = false;
      state.currentCity = list[0];
      state.locationNote = "";
      state.config.provinsi = list[0].provinsi;
      state.config.kabkota = list[0].kabkota;
      saveConfig();
      syncLocationSelectors();
      refreshSchedule(false);
    }
  });

  $("selectCity").addEventListener("change", () => {
    const prov = $("selectProv").value;
    const kab = $("selectCity").value;
    const found = (state.byProvince[prov] || []).find((c) => c.kabkota === kab);
    if (found) {
      state.config.autoLocation = false;
      state.currentCity = found;
      state.locationNote = "";
      state.config.provinsi = found.provinsi;
      state.config.kabkota = found.kabkota;
      saveConfig();
      syncLocationSelectors();
      setLocationDrawerOpen(false);
      refreshSchedule(false);
    }
  });

  $("btnRefresh").onclick = () => {
    if (state.config.autoLocation) detectCurrentLocation(false).then(() => refreshSchedule(true));
    else refreshSchedule(true);
  };

  $("volumeSlider").addEventListener("input", (e) => {
    const v = Number(e.target.value);
    state.config.volume = v;
    $("volumePct").textContent = `${v}%`;
    state.audioEl.volume = v / 100;
    saveConfig();
    syncNativeAndroidAlarms();
  });

  $("btnStopAudio").onclick = () => stopAudio();

  const vizPill = $("audioVizPill");
  if (vizPill) {
    vizPill.onclick = () => {
      if (state.playingKind) {
        stopAudio();
      } else if (!isAndroidApp() && !state.audioUnlocked && !$("btnUnlockAudio").classList.contains("hidden")) {
        $("btnUnlockAudio").click();
      } else {
        setStatus("🔊 Audio SIAGA — equalizer akan bergerak otomatis saat Tarhim, Adzan, atau Uji diputar.", "#34D399");
      }
    };
  }

  $("customAudioInput").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    const pid = e.target.dataset.pid;
    const reopenJumat = e.target.dataset.reopenJumat === "1";
    if (file && pid) {
      await CustomAudioStore.put(pid, file);
      if (state.customObjectUrls[pid]) URL.revokeObjectURL(state.customObjectUrls[pid]);
      state.customObjectUrls[pid] = URL.createObjectURL(file);
      if (pid === "jumat") {
        state.config.jumat.soundLabel = CUSTOM_AUDIO_LABEL;
        state.config.jumat.customName = file.name;
        saveConfig();
        refreshJumatToolbar();
        renderScheduleTable();
        setStatus(`📁 Audio khusus Hari Jumat disimpan: ${file.name}`, "#FBBF24");
        if (reopenJumat) openJumatModal();
      } else {
        state.config.alarms[pid].soundLabel = CUSTOM_AUDIO_LABEL;
        state.config.alarms[pid].customName = file.name;
        saveConfig();
        renderScheduleTable();
        setStatus(`📁 Audio khusus ${PRAYER_MAP[pid].name} disimpan: ${file.name}`, "#FBBF24");
      }
    } else {
      renderScheduleTable();
    }
  });

  // PWA Install Prompt & Service Worker
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    state.deferredInstallPrompt = e;
    if (!isAndroidApp()) {
      $("topBanner").classList.remove("hidden");
      $("btnInstallPwa").classList.remove("hidden");
      $("btnInstallPwa").onclick = async () => {
        state.deferredInstallPrompt.prompt();
        await state.deferredInstallPrompt.userChoice;
        $("btnInstallPwa").classList.add("hidden");
        hideAudioUnlockIfReady();
      };
    }
  });

  if ("serviceWorker" in navigator && !isAndroidApp() && location.protocol.startsWith("http")) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }

  await refreshSchedule(false);
  if (state.config.autoLocation) detectCurrentLocation(true);

  tick();
  setInterval(tick, 500);
}

// Ekspos helper untuk uji otomatis Node.js jika dijalankan di luar browser
if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    calculateOfflineKemenag,
    computeTarhimStartHHMM,
    matchCityFromLocation,
    tarhimLeadMinutes,
    isFridayDate,
    getPrayerDisplayName
  };
} else if (typeof window !== "undefined") {
  window.addEventListener("DOMContentLoaded", init);
}
