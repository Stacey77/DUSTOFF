const VERSION = 'v1.0.1'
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
    caches.open(STATIC_CACHE).then(cache => cache.addAll(PRECACHE_URLS))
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

async function putIfOk(cacheName, request, response) {
  if (!response || !response.ok || response.type === 'opaqueredirect') return
  try {
    const cache = await caches.open(cacheName)
    await cache.put(request, response)
  } catch {}
}

self.addEventListener('fetch', event => {
  const { request } = event
  if (request.method !== 'GET') return
  const url = new URL(request.url)
  if (url.origin !== self.location.origin) return
  if (url.pathname.startsWith('/api/')) return

  if (request.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const fresh = await fetch(request)
        putIfOk(RUNTIME_CACHE, request, fresh.clone())
        return fresh
      } catch {
        const runtime = await caches.open(RUNTIME_CACHE).then(c => c.match(request))
        if (runtime) return runtime
        const staticHit = await caches.open(STATIC_CACHE).then(c => c.match(request))
        if (staticHit) return staticHit
        const offline = await caches.match(OFFLINE_URL)
        return offline || new Response('Offline', { status: 503, statusText: 'Offline' })
      }
    })())
    return
  }

  if (url.pathname.match(/\.(png|jpg|jpeg|svg|gif|webp|ico|woff2?|ttf|otf|css|js)$/)) {
    event.respondWith((async () => {
      const cached = await caches.match(request)
      if (cached) return cached
      try {
        const fresh = await fetch(request)
        putIfOk(RUNTIME_CACHE, request, fresh.clone())
        return fresh
      } catch {
        return cached || Response.error()
      }
    })())
    return
  }

  event.respondWith((async () => {
    try {
      const fresh = await fetch(request)
      putIfOk(RUNTIME_CACHE, request, fresh.clone())
      return fresh
    } catch {
      return (await caches.match(request)) || Response.error()
    }
  })())
})

self.addEventListener('message', event => {
  if (event.data?.type === 'SKIP_WAITING') self.skipWaiting()
})
