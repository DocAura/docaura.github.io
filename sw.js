/* DocAura service worker: installs the site as an app, keeps the main tools working offline,
   and receives photos/PDFs shared from other apps (Share → DocAura).
   Pages: network first (always fresh), cached copy when offline.
   Our files (scripts, styles, tool engines): served from cache, refreshed in the background. */
const CACHE = 'docaura-v2';
const INBOX = 'docaura-inbox';
// Tools that keep working with no internet once the app has been opened online once
const OFFLINE_PAGES = ['./', './open/', './resize-image/', './compress-pdf/', './merge-pdf/', './split-pdf/', './jpg-to-pdf/',
  './pdf-to-jpg/', './signature-resize/', './passport-photo/', './photo-signature-joiner/', './image-converter/',
  './heic-to-jpg/', './organize-pdf/', './page-numbers/', './sign-pdf/', './unlock-pdf/', './protect-pdf/',
  './resize-image-to-20kb/', './resize-image-to-50kb/', './compress-pdf-to-100kb/', './compress-pdf-to-200kb/', './offline/'];
// Engines some of those tools load on demand (not visible in the page HTML)
const OFFLINE_EXTRA = ['./assets/vendor/pdf-lib.min.js', './assets/vendor/pdf.min.mjs', './assets/vendor/pdf.worker.min.mjs',
  './assets/vendor/jspdf.umd.min.js', './assets/vendor/libheif-bundle.js', './assets/vendor/qpdf/qpdf.js', './assets/vendor/qpdf/qpdf.wasm'];

const abs = (p) => new URL(p, self.registration.scope).href;

async function precache() {
  const c = await caches.open(CACHE);
  const assets = new Set(OFFLINE_EXTRA.map(abs));
  for (const p of OFFLINE_PAGES) {
    try {
      const res = await fetch(abs(p), { cache: 'no-cache' });
      if (!res.ok) continue;
      const html = await res.clone().text();
      await c.put(abs(p), res);
      for (const m of html.matchAll(/(?:src|href)="([^"]+?\/assets\/[^"]+?)"/g)) assets.add(new URL(m[1], abs(p)).href);
    } catch (e) { /* offline during install: skip */ }
  }
  for (const a of assets) {
    try { if (!(await c.match(a))) { const r = await fetch(a); if (r.ok) await c.put(a, r); } } catch (e) {}
  }
}

self.addEventListener('install', (e) => { self.skipWaiting(); e.waitUntil(precache().catch(() => {})); });
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE && k !== INBOX).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

// Share target: other apps POST files to ./open/ — keep them in this phone's inbox, then show the chooser
async function receiveShare(req) {
  try {
    const form = await req.formData();
    const files = form.getAll('files').filter((f) => f && typeof f === 'object' && f.size > 0);
    await caches.delete(INBOX);
    const c = await caches.open(INBOX);
    const meta = files.map((f) => ({ name: f.name || 'shared-file', type: f.type || 'application/octet-stream' }));
    await Promise.all(files.map((f, i) => c.put('/__inbox/' + i, new Response(f, { headers: { 'content-type': meta[i].type } }))));
    await c.put('/__inbox/meta', new Response(JSON.stringify(meta), { headers: { 'content-type': 'application/json' } }));
  } catch (e) {}
  return Response.redirect(abs('./open/?shared=1'), 303);
}

self.addEventListener('fetch', (e) => {
  const req = e.request, url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (req.method === 'POST' && /\/open\/?$/.test(url.pathname)) { e.respondWith(receiveShare(req)); return; }
  if (req.method !== 'GET') return;
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then((res) => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(url.origin + url.pathname, copy)); }
      return res;
    }).catch(() => caches.match(url.origin + url.pathname).then((r) => r || caches.match(abs('./offline/'))).then((r) => r || caches.match(abs('./')))));
    return;
  }
  if (!/\/assets\//.test(url.pathname)) return;
  e.respondWith(caches.open(CACHE).then((c) => c.match(req).then((hit) => {
    const net = fetch(req).then((res) => { if (res.ok && res.status === 200) c.put(req, res.clone()); return res; }).catch(() => hit);
    return hit || net;
  })));
});
