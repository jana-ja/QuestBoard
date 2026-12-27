/*
 * Runs in the browser next to the page and lets the app start without a connection.
 * It only stores the files of the frontend. Answers of the API are never stored.
 *
 * The build puts in the list of files and a version, see plugin.ts. If one file changes,
 * this script changes too, and that is how the browser notices a new version.
 */
const FILES = __FILES__
const PREFIX = 'quest-board-'
const CACHE = PREFIX + __VERSION__

// All files or none: if one is missing, the browser keeps the old version.
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(CACHE)
      // "no-cache" asks the server whether the file is still the same.
      .then((cache) => cache.addAll(FILES.map((file) => new Request(file, { cache: 'no-cache' })))),
  )
})

// A new version waits until the old one is not used any more, or until the page says so.
self.addEventListener('message', (event) => {
  if (event.data === 'activate') {
    void self.skipWaiting()
  }
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => keys.filter((key) => key.startsWith(PREFIX) && key !== CACHE))
      .then((old) => Promise.all(old.map((key) => caches.delete(key)))),
  )
})

self.addEventListener('fetch', (event) => {
  const { request } = event
  const url = new URL(request.url)
  if (request.method !== 'GET' || url.origin !== self.location.origin) {
    return
  }
  // The browser handles these as if there was no service worker. Only then it can ask
  // for the password of the site.
  if (url.pathname.startsWith('/api/') || url.pathname === '/login') {
    return
  }
  if (FILES.includes(url.pathname)) {
    event.respondWith(stored(url.pathname, request))
  } else if (request.mode === 'navigate') {
    event.respondWith(stored('/', request)) // the app decides what /board shows
  }
})

async function stored(file, request) {
  const cache = await caches.open(CACHE)
  return (await cache.match(file, { ignoreVary: true })) ?? fetch(request)
}
