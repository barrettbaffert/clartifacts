/* clartifacts service worker — offline-first
   Bump VERSION whenever any page is updated so devices pick up changes. */
const VERSION = "clartifacts-v37";
/* Bee Prep word clips (audio/bee/): thousands of small files, fetched as he
   reaches them. They live in their own cache so a VERSION bump doesn't throw
   them away, and are never part of CORE. Bump BEE_AUDIO only if clips are
   re-rendered. */
const BEE_AUDIO = "bee-audio-v1";
const CORE = [
  "./",
  "index.html",
  "spelling.html",
  "bee.html",
  "bee-data.enc",
  "chapel-lines.html",
  "audio/chapel/skit-cue.m4a",
  "audio/chapel/skit-line.m4a",
  "audio/chapel/skit-next.m4a",
  "audio/chapel/a1-cue.m4a",
  "audio/chapel/a1-line.m4a",
  "audio/chapel/a2-cue.m4a",
  "audio/chapel/a2-es.m4a",
  "audio/chapel/a2-line.m4a",
  "audio/chapel/a3-cue.m4a",
  "audio/chapel/a3-line.m4a",
  "audio/chapel/your-turn.m4a",
  "space-finder-2v2.html",
  "space-finder-9v9.html",
  "wheel-trainer.html",
  "icon-shrimp.png",
  "icon-spell.png",
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    // cache: "reload" skips the browser's HTTP cache — GitHub Pages sends
    // max-age=600, so a plain addAll right after a deploy could store the
    // previous page under the new VERSION and keep serving it.
    caches.open(VERSION)
      .then((c) => c.addAll(CORE.map((u) => new Request(u, { cache: "reload" }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION && k !== BEE_AUDIO).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  e.respondWith(
    caches.match(e.request, { ignoreSearch: true }).then((hit) => {
      if (hit) return hit;
      return fetch(e.request).then((res) => {
        // Don't pin a 404 (e.g. a narration clip not rendered yet) until the
        // next VERSION bump. Cross-origin font files come back opaque with
        // ok === false even on success, so keep caching those.
        if (!res.ok && res.type !== "opaque") return res;
        // Best-effort runtime caching (includes fonts); failures are fine.
        const copy = res.clone();
        const bucket = e.request.url.indexOf("/audio/bee/") >= 0 ? BEE_AUDIO : VERSION;
        caches.open(bucket).then((c) => c.put(e.request, copy)).catch(() => {});
        return res;
      });
    })
  );
});
