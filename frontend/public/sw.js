/* YatraOne service worker: keeps the app and the pages a traveler has opened available offline.
 *
 * - The app shell (index.html) is fetched from the network first and served from cache offline.
 * - Built assets under /assets/ have hashed names, so they are served from cache once fetched.
 * - Photos and fonts are served from cache and refreshed in the background.
 * - Public API reads (destinations, stays, food, culture, permits…) go to the network first,
 *   with a saved copy as the fallback. Only the read-only paths listed in PUBLIC_API are cached:
 *   they return the same data to everyone, so nothing private (plans, bookings, accounts) ever
 *   lands in this shared cache. Private trip plans are saved separately by the app, per account.
 */

const VERSION = 'v1'
const SHELL = `yatra-shell-${VERSION}`
const ASSETS = `yatra-assets-${VERSION}`
const MEDIA = `yatra-media-${VERSION}`
const API = `yatra-api-${VERSION}`
const KEEP = [SHELL, ASSETS, MEDIA, API]
const SHELL_FILES = ['/', '/manifest.webmanifest', '/favicon.svg', '/icons/icon-192.png']
const API_TIMEOUT_MS = 6000
const PUBLIC_API = [
  /^\/api\/v1\/explore\/destinations(\/[a-z0-9-]+)?$/,
  /^\/api\/v1\/explore\/food$/,
  /^\/api\/v1\/explore\/languages$/,
  /^\/api\/v1\/stays(\/.*)?$/,
  /^\/api\/v1\/cultures(\/[a-z0-9-]+)?$/,
  /^\/api\/v1\/travel-info(\/.*)?$/,
  /^\/api\/v1\/rentals\/vehicles$/,
  /^\/api\/v1\/blogs$/,
  /^\/api\/v1\/blogs\/posts\/[a-z0-9-]+$/,
  /^\/api\/v1\/blogs\/authors\/\d+$/,
]
const MAX_MEDIA = 250
const MAX_API = 300

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(SHELL).then((cache) => cache.addAll(SHELL_FILES)).then(() => self.skipWaiting()))
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((names) => Promise.all(names.filter((name) => name.startsWith('yatra-') && !KEEP.includes(name)).map((name) => caches.delete(name))))
      .then(() => self.clients.claim()),
  )
})

self.addEventListener('message', (event) => {
  if (event.data?.type === 'clear-api-cache') {
    event.waitUntil(caches.delete(API))
  }
})

async function trim(cacheName, max) {
  const cache = await caches.open(cacheName)
  const keys = await cache.keys()
  for (const key of keys.slice(0, Math.max(0, keys.length - max))) await cache.delete(key)
}

function withOfflineHeader(response) {
  const headers = new Headers(response.headers)
  headers.set('X-Yatra-Offline-Copy', '1')
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers })
}

async function networkFirst(request, cacheName, { timeout, mark } = {}) {
  const cache = await caches.open(cacheName)
  try {
    const response = await (timeout
      ? Promise.race([fetch(request), new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), timeout))])
      : fetch(request))
    if (response.ok) {
      await cache.put(request, response.clone())
      if (cacheName === API) void trim(API, MAX_API)
    }
    return response
  } catch (error) {
    const saved = await cache.match(request)
    if (saved) return mark ? withOfflineHeader(saved) : saved
    throw error
  }
}

async function cacheFirst(request, cacheName) {
  const cache = await caches.open(cacheName)
  const saved = await cache.match(request)
  if (saved) return saved
  const response = await fetch(request)
  if (response.ok) await cache.put(request, response.clone())
  return response
}

async function staleWhileRevalidate(request, cacheName, max) {
  const cache = await caches.open(cacheName)
  const saved = await cache.match(request)
  const refresh = fetch(request)
    .then(async (response) => {
      if (response.ok || response.type === 'opaque') {
        await cache.put(request, response.clone())
        void trim(cacheName, max)
      }
      return response
    })
    .catch(() => undefined)
  return saved ?? (await refresh) ?? Response.error()
}

async function appShell(request) {
  try {
    const response = await fetch(request)
    if (response.ok) (await caches.open(SHELL)).put('/', response.clone())
    return response
  } catch {
    return (await caches.match('/', { cacheName: SHELL })) ?? Response.error()
  }
}

self.addEventListener('fetch', (event) => {
  const { request } = event
  if (request.method !== 'GET') return
  const url = new URL(request.url)

  if (request.mode === 'navigate' && url.origin === self.location.origin) {
    event.respondWith(appShell(request))
    return
  }

  if (url.origin === self.location.origin && url.pathname.startsWith('/api/')) {
    if (PUBLIC_API.some((pattern) => pattern.test(url.pathname))) {
      event.respondWith(networkFirst(request, API, { timeout: API_TIMEOUT_MS, mark: true }))
    }
    return
  }

  if (url.origin === self.location.origin && url.pathname.startsWith('/assets/')) {
    event.respondWith(cacheFirst(request, ASSETS))
    return
  }

  if (request.destination === 'image' || request.destination === 'font') {
    event.respondWith(staleWhileRevalidate(request, MEDIA, MAX_MEDIA))
  }
})
