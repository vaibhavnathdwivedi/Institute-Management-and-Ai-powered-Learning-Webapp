const CACHE_NAME = "tht-learnify-v1";

const PRECACHE_URLS = [
  "/",
  "/schools/dashboard/",
  "/competitionhub/",
  "/practicehub/",
  "/static/css/theme-v2.css",
  "/static/css/schools/dashboard.css",
  "/static/css/accounts/profile.css",
  "/static/css/teacher-dashboard-v2.css",
  "/static/pwa/offline.html"
];

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => {
      return cache.addAll(PRECACHE_URLS).catch(err => {
        console.warn("Precache failed:", err);
      });
    })
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys().then(keys => {
      return Promise.all(
        keys
          .filter(key => key !== CACHE_NAME)
          .map(oldKey => caches.delete(oldKey))
      );
    })
  );
});

self.addEventListener("fetch", event => {
  const req = event.request;
  const url = new URL(req.url);

  if (url.pathname.startsWith("/static/")) {
    event.respondWith(
      caches.match(req).then(cached => {
        return (
          cached ||
          fetch(req).then(netRes => {
            return caches.open(CACHE_NAME).then(cache => {
              cache.put(req, netRes.clone());
              return netRes;
            });
          })
        );
      })
    );
    return;
  }

  event.respondWith(
    fetch(req)
      .then(res => {
        const resClone = res.clone();
        caches.open(CACHE_NAME).then(cache => cache.put(req, resClone));
        return res;
      })
      .catch(() =>
        caches.match(req).then(match => {
          if (match) return match;
          if (req.headers.get("accept")?.includes("text/html")) {
            return caches.match("/static/pwa/offline.html");
          }
        })
      )
  );
});
