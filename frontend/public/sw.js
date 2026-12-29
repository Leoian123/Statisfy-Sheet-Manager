// L'app installata sul telefono (D727). Un compito solo: se il server non risponde, mostrare /offline.html al posto
// della pagina d'errore del browser. Non conserva schede, risposte delle API o versioni dell'app: ciò che si vede viene
// sempre dal server. Se cambia offline.html o la sua icona, cambia anche questo nome.
const CACHE = "statisfy-offline-1";
const FILE = ["/offline.html", "/icone/icona-192.png"];
// il proxy o il tunnel rispondono, il server dietro no (le 52x e 530 sono di Cloudflare)
const spento = (stato) => (stato >= 502 && stato <= 504) || (stato >= 520 && stato <= 530);

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILE.map((f) => new Request(f, { cache: "reload" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys()
    .then((nomi) => Promise.all(nomi.filter((n) => n.startsWith("statisfy-offline-") && n !== CACHE).map((n) => caches.delete(n))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const { pathname, origin } = new URL(e.request.url);
  if (e.request.mode === "navigate") {
    e.respondWith(fetch(e.request)
      .then(async (r) => (spento(r.status) ? (await caches.match("/offline.html")) || r : r))
      .catch(async (x) => { const p = await caches.match("/offline.html"); if (p) return p; throw x; }));
  } else if (origin === self.location.origin && pathname === "/icone/icona-192.png") {
    e.respondWith(fetch(e.request).catch(() => caches.match(pathname)));
  }
});
