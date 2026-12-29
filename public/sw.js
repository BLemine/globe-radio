// Keeps the app itself available offline. Audio and the station directory always go to the network.
const PREFIX = 'globe-radio-', CACHE = PREFIX + '__VERSION__', FONTS = PREFIX + 'fonts';
const FILES = ['./', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'icon-180.png'];
const FONT_HOSTS = ['fonts.googleapis.com', 'fonts.gstatic.com'];

self.addEventListener('install', e => e.waitUntil(
  // Right after a deploy the server can still hand out the old page. Installing that would pin it, so check first:
  // if the page isn't this version, installing fails and the browser tries again later.
  fetch('./', { cache: 'reload' }).then(r => r.text()).then(async html => {
    if (!html.includes('content="__VERSION__"')) throw Error('page not deployed yet');
    const c = await caches.open(CACHE);
    await c.addAll(FILES.filter(f => f !== './').map(f => new Request(f, { cache: 'reload' })));
    await c.put('./', new Response(html, { headers: { 'Content-Type': 'text/html; charset=utf-8' } }));
  }).then(() => self.skipWaiting())));

// github.io shares one origin between projects, so only this app's caches are removed.
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith(PREFIX) && k !== CACHE && k !== FONTS).map(k => caches.delete(k))))
    .then(() => self.clients.claim())));

self.addEventListener('fetch', e => {
  const { request } = e, url = new URL(request.url);
  if (request.method !== 'GET') return;
  if (FONT_HOSTS.includes(url.hostname)) {
    e.respondWith(caches.open(FONTS).then(async c => {
      const hit = await c.match(request);
      if (hit) return hit;
      const res = await fetch(request);
      if (res.ok || res.type === 'opaque') c.put(request, res.clone());
      return res;
    }));
  } else if (url.origin === location.origin) {
    e.respondWith(caches.open(CACHE).then(c => c.match(request.mode === 'navigate' ? './' : request, { ignoreSearch: true })).then(hit => hit || fetch(request)));
  }
});
