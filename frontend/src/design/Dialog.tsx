import { useCallback, useEffect, useId, useRef, type MouseEvent, type ReactNode } from 'react'

import styles from './Dialog.module.css'
import { Sheet } from './Sheet'
import { UnsavedInputContext } from './unsavedInput'
import { useBackCloses } from './useBackCloses'

interface DialogProps {
  title: string
  open: boolean
  /** Also called for the Escape key, for going back and for a tap next to the dialog. */
  onClose: () => void
  children: ReactNode
}

/**
 * A sheet of paper on top of the page. The browser keeps the focus inside of it and
 * gives it back afterwards. The content only exists while it is open. A tap next to it
 * closes it, unless something would be lost: see useUnsavedInput.
 */
export function Dialog({ title, open, onClose, children }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  useBackCloses(open, onClose)

  const hasInput = useRef(false)
  const tellHasInput = useCallback((has: boolean) => {
    hasInput.current = has
  }, [])

  // Both ends of a click have to be outside. Selecting text and letting go of the mouse
  // next to the dialog is a click for the browser as well.
  const startedOutside = useRef(false)
  const closeFromOutside = (event: MouseEvent<HTMLDialogElement>) => {
    if (startedOutside.current && isOutside(event) && !hasInput.current) {
      onClose()
    }
    startedOutside.current = false
  }

  useEffect(() => {
    const dialog = ref.current
    if (open && !dialog?.open) {
      dialog?.showModal()
    } else if (!open) {
      dialog?.close()
    }
  }, [open])

  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      className={styles.dialog}
      onClose={onClose}
      onPointerDown={(event) => {
        startedOutside.current = isOutside(event)
      }}
      onClick={closeFromOutside}
    >
      {open && (
        <UnsavedInputContext value={tellHasInput}>
          <Sheet>
            <h2 id={titleId}>{title}</h2>
            {children}
          </Sheet>
        </UnsavedInputContext>
      )}
    </dialog>
  )
}

/** What lies over the page belongs to the dialog element, so only the position tells. */
function isOutside(event: MouseEvent<HTMLDialogElement>): boolean {
  const { left, right, top, bottom } = event.currentTarget.getBoundingClientRect()
  const { target, currentTarget, clientX: x, clientY: y } = event
  return target === currentTarget && (x < left || x > right || y < top || y > bottom)
}
