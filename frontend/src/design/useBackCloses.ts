import { useEffect, useEffectEvent, useRef } from 'react'
import { useLocation, useNavigate } from 'react-router'

interface DialogState {
  isDialog?: boolean
}

/**
 * "Back" closes only the dialog and stays in the view: while the dialog is open, there is
 * one more entry in the history of the browser. Some browsers on phones close a dialog
 * themselves, that ends up here like any other way to close it.
 */
export function useBackCloses(open: boolean, onClose: () => void) {
  const navigate = useNavigate()
  const { pathname, state } = useLocation()
  const hasEntry = useRef(false)

  const addEntry = useEffectEvent(() => {
    hasEntry.current = true
    void navigate(pathname, { state: { ...(state as object | null), isDialog: true } })
  })
  const removeEntry = useEffectEvent(() => {
    hasEntry.current = false
    void navigate(-1)
  })
  const wentBack = useEffectEvent(() => {
    hasEntry.current = false
    onClose()
  })

  useEffect(() => {
    if (!open) {
      if (hasEntry.current) {
        removeEntry()
      }
      return
    }
    if (!hasEntry.current) {
      addEntry()
    }
    // Only depends on "open": the router renders again during this event, and a listener
    // that is replaced meanwhile would miss it.
    const listener = () => wentBack()
    window.addEventListener('popstate', listener)
    return () => window.removeEventListener('popstate', listener)
  }, [open])
}

/**
 * Loading the page again, or signing in again, closes a dialog but leaves its entry in
 * the history. Without this, the next "back" would seem to do nothing.
 */
export function useNoLeftoverDialog() {
  const navigate = useNavigate()
  const { state } = useLocation()
  const isLeftover = useRef(Boolean((state as DialogState | null)?.isDialog))

  useEffect(() => {
    if (isLeftover.current) {
      isLeftover.current = false
      void navigate(-1)
    }
  }, [navigate])
}
