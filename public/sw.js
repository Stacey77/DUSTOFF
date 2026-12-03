const VERSION = 'v1.0.0'
const STATIC_CACHE = `civicstack-static-${VERSION}`
const RUNTIME_CACHE = `civicstack-runtime-${VERSION}`
const OFFLINE_URL = '/offline.html'

const PRECACHE_URLS = [
  '/',
  '/offline.html',
  '/manifest.json',
  '/icon.svg',
  '/icon-192.png',
  '/icon-512.png',
]

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(STATIC_CACHE)
      .then(cache => cache.addAll(PRECACHE_URLS).catch(() => {}))
      .then(() => self.skipWaiting())
  )
})

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(
      keys.filter(k => k !== STATIC_CACHE && k !== RUNTIME_CACHE)
          .map(k => caches.delete(k))
    )).then(() => self.clients.claim())
  )
})

self.addEventListener('fetch', event => {
  const { request } = event
  if (request.method !== 'GET') return
  const url = new URL(request.url)
  if (url.origin !== self.location.origin) return
  if (url.pathname.startsWith('/api/')) return

  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request)
        .then(res => {
          const copy = res.clone()
          caches.open(RUNTIME_CACHE).then(c => c.put(request, copy)).catch(() => {})
          return res
        })
        .catch(async () => {
          const cached = await caches.match(request)
          return cached || caches.match(OFFLINE_URL) || new Response('Offline', { status: 503 })
        })
    )
    return
  }

  if (url.pathname.match(/\.(png|jpg|jpeg|svg|gif|webp|ico|woff2?|ttf|otf|css|js)$/)) {
    event.respondWith(
      caches.match(request).then(cached =>
        cached || fetch(request).then(res => {
          const copy = res.clone()
          caches.open(RUNTIME_CACHE).then(c => c.put(request, copy)).catch(() => {})
          return res
        }).catch(() => cached)
      )
    )
    return
  }

  event.respondWith(
    fetch(request)
      .then(res => {
        const copy = res.clone()
        caches.open(RUNTIME_CACHE).then(c => c.put(request, copy)).catch(() => {})
        return res
      })
      .catch(() => caches.match(request))
  )
})

self.addEventListener('message', event => {
  if (event.data?.type === 'SKIP_WAITING') self.skipWaiting()
})
