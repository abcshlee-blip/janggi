/* 명인 장기 PWA · 서비스 워커
   - install : 앱 껍데기(index/manifest/아이콘) + 외부 CDN을 캐시에 미리 저장
   - activate: 이전 버전 캐시 삭제 + 바로 제어권 획득
   - fetch   : 화면 이동은 네트워크 우선(실패 시 캐시), 외부 CDN·폰트는 캐시 우선,
               같은 사이트 자원은 네트워크 우선(실패 시 캐시)
   덕분에 비행기 모드나 신호가 약한 곳에서도 대국 화면이 그대로 뜬다.
*/
const CACHE_VERSION = "myeongin-janggi-v5";
const SHELL_CACHE = CACHE_VERSION + "-shell";
const RUNTIME_CACHE = CACHE_VERSION + "-runtime";

// 앱 껍데기 — 설치할 때 무조건 받아 둔다
const SHELL = [
  "./",
  "./index.html",
  "./manifest.json",
  "./icon-192.png",
  "./icon-512.png",
  "./icon-maskable-512.png",
  "./apple-touch-icon.png"
];

// HTML 안에서 쓰는 외부 자원 — 첫 실행부터 오프라인에서도 동작하도록 미리 받아 둔다
const CDN_PRECACHE = [
  "https://cdn.tailwindcss.com/3.4.17",
  "https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@600;700;900&family=Noto+Sans+KR:wght@400;500;600;700&display=swap"
];

// opaque(no-cors) 응답도 저장할 수 있도록 fetch 후 put (cache.add 는 status 0 을 거부함)
async function putAll(cacheName, urls) {
  const cache = await caches.open(cacheName);
  await Promise.all(urls.map(async (url) => {
    try {
      const res = await fetch(url, { mode: "no-cors", credentials: "omit" });
      if (res && (res.status === 200 || res.type === "opaque")) {
        await cache.put(url, res.clone());
      }
    } catch (e) {
      /* 하나 실패해도 나머지는 계속 */
    }
  }));
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    Promise.all([
      putAll(SHELL_CACHE, SHELL),
      putAll(RUNTIME_CACHE, CDN_PRECACHE)
    ]).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys
          .filter((key) => key !== SHELL_CACHE && key !== RUNTIME_CACHE)
          .map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

// 캐시에 넣어도 되는 응답인지 (CDN의 opaque 응답은 status 0)
function cacheable(res) {
  return res && (res.status === 200 || res.type === "opaque");
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  let url;
  try {
    url = new URL(req.url);
  } catch (e) {
    return;
  }
  if (url.protocol !== "http:" && url.protocol !== "https:") return;

  // 1) 화면 이동: 네트워크 우선 → 실패하면 캐시된 앱 껍데기
  if (req.mode === "navigate") {
    event.respondWith((async () => {
      try {
        const fresh = await fetch(req);
        if (cacheable(fresh)) {
          const cache = await caches.open(SHELL_CACHE);
          cache.put("./index.html", fresh.clone());
        }
        return fresh;
      } catch (err) {
        return (await caches.match("./index.html", { ignoreSearch: true }))
          || (await caches.match("./"))
          || Response.error();
      }
    })());
    return;
  }

  // 2) 외부 CDN·폰트: 캐시 먼저, 뒤에서 새 버전으로 갱신 (한 번 열면 오프라도 동작)
  if (url.origin !== self.location.origin) {
    event.respondWith((async () => {
      const cache = await caches.open(RUNTIME_CACHE);
      const cached = await cache.match(req, { ignoreSearch: false });
      const network = fetch(req)
        .then((res) => {
          if (cacheable(res)) cache.put(req, res.clone());
          return res;
        })
        .catch(() => null);
      return cached || (await network) || Response.error();
    })());
    return;
  }

  // 3) 같은 사이트 자원(아이콘·manifest 등): 네트워크 우선 → 실패하면 캐시
  event.respondWith((async () => {
    try {
      const fresh = await fetch(req);
      if (cacheable(fresh)) {
        const cache = await caches.open(SHELL_CACHE);
        cache.put(req, fresh.clone());
      }
      return fresh;
    } catch (err) {
      const cached = await caches.match(req, { ignoreSearch: true });
      if (cached) return cached;
      throw err;
    }
  })());
});
