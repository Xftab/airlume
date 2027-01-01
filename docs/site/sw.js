/* Airlume: the last page and the last reading, kept for when there is no connection.
   - The network is always asked first. The store answers only when the network fails or is too slow.
   - Whatever comes from the store carries "x-airlume-saved: 1"; the page then says so, with the reading's own time.
   - To replace this worker, publish a new one: it takes over at once. Raise VERSION when the list of files changes.
   - To remove it for everyone, set SW_ON = false in index.html (the page is network first, so the next visit gets it). */
const VERSION = "1";
const STORE = "airlume-" + VERSION;
const SCOPE = new URL("./", self.location.href);
const PAGE = SCOPE.href;
const FILES = ["./", "./site-data.json", "./copy.json", "./manifest.webmanifest", "./icon-192.png"].map(f => new URL(f, SCOPE).href);

self.addEventListener("install", event => {
  self.skipWaiting();
  /* one missing file must not stop the rest */
  event.waitUntil(caches.open(STORE).then(store => Promise.allSettled(FILES.map(f => store.add(f)))));
});

self.addEventListener("activate", event => {
  /* only this site's stores: other projects share the address */
  event.waitUntil(caches.keys()
    .then(names => Promise.all(names.filter(n => n.startsWith("airlume-") && n !== STORE).map(n => caches.delete(n))))
    .then(() => self.clients.claim()));
});

async function fromStore(key) {
  const hit = await (await caches.open(STORE)).match(key);
  if (!hit) return null;
  const headers = new Headers(hit.headers);
  headers.set("x-airlume-saved", "1");
  return new Response(hit.body, { status: hit.status, statusText: hit.statusText, headers });
}

function networkFirst(event, key, patience) {
  const net = fetch(event.request).then(res => {
    if (res.ok && res.type === "basic" && !res.redirected) {
      const copy = res.clone();
      event.waitUntil(caches.open(STORE).then(store => store.put(key, copy)).catch(() => {}));
    }
    return res;
  });
  event.waitUntil(net.catch(() => {}));
  const slow = new Promise(ok => setTimeout(ok, patience)).then(() => fromStore(key)).then(hit => hit || net);
  const safe = net.then(res => res.ok ? res : fromStore(key).then(hit => hit || res), err => fromStore(key).then(hit => { if (hit) return hit; throw err; }));
  return Promise.race([safe, slow]);
}

self.addEventListener("fetch", event => {
  const req = event.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== SCOPE.origin || !url.pathname.startsWith(SCOPE.pathname)) return;
  const path = url.pathname.slice(SCOPE.pathname.length);
  if (req.mode === "navigate") {
    if (path === "" || path === "index.html") event.respondWith(networkFirst(event, PAGE, 6000));
    return;
  }
  const key = SCOPE.href + path;
  if (/\.json$/.test(path)) event.respondWith(networkFirst(event, key, 8000));
  else if (FILES.includes(key)) event.respondWith(networkFirst(event, key, 4000));
});
