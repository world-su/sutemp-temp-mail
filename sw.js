/* SuTemp PWA service worker.
   Rules: cache ONLY the static shell (css/js/icons/manifest).
   Pages are network-first (cache is offline fallback only).
   /api/ and all mail data are NEVER cached; non-GET and cross-origin pass through.
   Bump VERSION on shell changes: old caches are deleted on activate. */
"use strict";
var VERSION = "sutemp-shell-20270103b";
var SHELL = [
  "/shared.css?v=20270103b",
  "/shared.js?v=20270103b",
  "/manifest.webmanifest",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
  "/icons/icon-maskable-512.png",
  "/icons/apple-touch-icon.png"
];
var PAGES = ["/", "/index.html", "/guide.html", "/faq.html", "/api.html", "/privacy.html"];

self.addEventListener("install", function (e) {
  e.waitUntil(
    caches.open(VERSION)
      .then(function (c) { return c.addAll(SHELL); })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener("activate", function (e) {
  e.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.filter(function (k) { return k !== VERSION; })
          .map(function (k) { return caches.delete(k); }));
      })
      .then(function () { return self.clients.claim(); })
  );
});

self.addEventListener("message", function (e) {
  if (e.data === "SKIP_WAITING") self.skipWaiting();
});

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;                       // never touch writes
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;        // QR service etc.: pass through
  if (url.pathname.indexOf("/api/") === 0) return;        // mail/API data: network only, never cached

  var isPage = req.mode === "navigate" || PAGES.indexOf(url.pathname) !== -1;
  if (isPage) {
    // network-first; refresh the offline copy, fall back to it when offline
    e.respondWith(
      fetch(req).then(function (res) {
        if (res && res.ok) {
          var copy = res.clone();
          caches.open(VERSION).then(function (c) { c.put(url.pathname === "/" ? "/" : url.pathname, copy); });
        }
        return res;
      }).catch(function () {
        return caches.match(url.pathname).then(function (hit) {
          return hit || caches.match("/");
        });
      })
    );
    return;
  }

  var isShell = url.pathname !== "/sw.js" && /\.(?:css|js|png|svg|webmanifest)$/.test(url.pathname);
  if (isShell) {
    // stale-while-revalidate for the static shell only
    e.respondWith(
      caches.open(VERSION).then(function (c) {
        return c.match(req).then(function (hit) {
          var net = fetch(req).then(function (res) {
            if (res && res.ok) c.put(req, res.clone());
            return res;
          }).catch(function () { return hit; });
          return hit || net;
        });
      })
    );
  }
  // anything else: default network handling, no caching
});
