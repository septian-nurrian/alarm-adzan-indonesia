const CACHE_NAME = "alarm-adzan-v2";
const APP_SHELL = [
  "./",
  "./style.css",
  "./app.js",
  "./manifest.json",
  "./data/kota_indonesia.json",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./sounds/imsak_sirine.mp3",
  "./sounds/imsak_nada_lembut.mp3",
  "./sounds/adzan_subuh.mp3",
  "./sounds/adzan_umum.mp3"
];

function stripRedirect(resp) {
  if (!resp || !resp.redirected) return resp;
  const headers = new Headers(resp.headers);
  return new Response(resp.body, {
    status: resp.status,
    statusText: resp.statusText,
    headers
  });
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) =>
      Promise.all(
        APP_SHELL.map((asset) =>
          fetch(asset, { cache: "no-cache" })
            .then((resp) => {
              if (resp && resp.ok) {
                return cache.put(asset, stripRedirect(resp));
              }
            })
            .catch(() => {})
        )
      )
    )
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  // Biarkan API eksternal (Kemenag / geolokasi) langsung ke jaringan
  if (url.origin !== self.location.origin) return;
  // Biarkan audio range request (streaming MP3 besar) langsung ke jaringan
  if (req.headers.has("range") || url.pathname.endsWith("tarhim_yasmara.mp3")) return;

  // Navigasi halaman (termasuk saat membuka PWA dari layar utama / /index.html):
  // selalu kembalikan respons non-redirect agar Chrome Android tidak ERR_FAILED
  if (req.mode === "navigate") {
    event.respondWith(
      fetch("./", { cache: "no-cache" })
        .then((resp) => {
          const clean = stripRedirect(resp);
          if (clean && clean.status === 200) {
            const copy = clean.clone();
            caches.open(CACHE_NAME).then((c) => c.put("./", copy)).catch(() => {});
          }
          return clean;
        })
        .catch(() =>
          caches.match("./").then((cached) => (cached ? stripRedirect(cached) : new Response("Offline", { status: 503 })))
        )
    );
    return;
  }

  // Aset statis lain (CSS, JS, JSON, ikon, suara singkat)
  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return stripRedirect(cached);
      return fetch(req).then((resp) => {
        const clean = stripRedirect(resp);
        if (clean && clean.status === 200) {
          const copy = clean.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy)).catch(() => {});
        }
        return clean;
      });
    })
  );
});
