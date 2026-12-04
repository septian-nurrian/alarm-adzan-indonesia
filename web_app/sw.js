const CACHE_NAME = "alarm-adzan-v1";
const APP_SHELL = [
  "./",
  "./index.html",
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

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL)).catch(() => {})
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

  // Untuk file audio besar (range request), ambil langsung dari cache atau jaringan
  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;
      return fetch(req).then((resp) => {
        if (resp && resp.status === 200 && !url.pathname.endsWith("tarhim_yasmara.mp3")) {
          const clone = resp.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, clone)).catch(() => {});
        }
        return resp;
      });
    })
  );
});
