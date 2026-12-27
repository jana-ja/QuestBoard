import { useEffect, useState } from 'react'

/**
 * Starts the service worker and notices when there is a newer version of the app. It is
 * never loaded without asking, because that would throw away what is being typed.
 */
export function useUpdate() {
  const [waiting, setWaiting] = useState<ServiceWorker | null>(null)

  useEffect(() => {
    // Not during development: there the files change all the time.
    if (!import.meta.env.PROD || !('serviceWorker' in navigator)) {
      return
    }
    const stop = new AbortController()
    void watch(setWaiting, stop.signal)
    return () => stop.abort()
  }, [])

  function load() {
    if (waiting?.state !== 'installed') {
      location.reload() // another tab was faster
      return
    }
    // Only this tab: in another one somebody may be typing.
    navigator.serviceWorker.addEventListener('controllerchange', () => location.reload(), {
      once: true,
    })
    waiting.postMessage('activate')
  }

  return { isReady: waiting !== null, load }
}

async function watch(onWaiting: (worker: ServiceWorker) => void, signal: AbortSignal) {
  let registration: ServiceWorkerRegistration
  try {
    registration = await navigator.serviceWorker.register('/sw.js')
  } catch {
    return // The app works without it, for example in some private windows.
  }

  function check() {
    // Without a controller this is the first visit and there is nothing to replace.
    if (!signal.aborted && registration.waiting && navigator.serviceWorker.controller) {
      onWaiting(registration.waiting)
    }
  }
  check()
  registration.addEventListener(
    'updatefound',
    () => registration.installing?.addEventListener('statechange', check, { signal }),
    { signal },
  )

  // An installed app can stay open for days. The browser itself only looks for a new
  // version when a page is loaded.
  function lookForUpdate() {
    if (document.visibilityState === 'visible') {
      registration.update().catch(() => undefined) // no connection: next time
    }
  }
  document.addEventListener('visibilitychange', lookForUpdate, { signal })
  window.addEventListener('focus', lookForUpdate, { signal })
}
