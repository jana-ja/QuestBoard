import { useEffect, useId, useRef, type ReactNode } from 'react'

import styles from './Dialog.module.css'
import { Sheet } from './Sheet'
import { useBackCloses } from './useBackCloses'

interface DialogProps {
  title: string
  open: boolean
  /** Also called for the Escape key and for going back. */
  onClose: () => void
  children: ReactNode
}

/**
 * A sheet of paper on top of the page. The browser keeps the focus inside of it and
 * gives it back afterwards. The content only exists while it is open.
 */
export function Dialog({ title, open, onClose, children }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  useBackCloses(open, onClose)

  useEffect(() => {
    const dialog = ref.current
    if (open && !dialog?.open) {
      dialog?.showModal()
    } else if (!open) {
      dialog?.close()
    }
  }, [open])

  return (
    <dialog ref={ref} aria-labelledby={titleId} className={styles.dialog} onClose={onClose}>
      {open && (
        <Sheet>
          <h2 id={titleId}>{title}</h2>
          {children}
        </Sheet>
      )}
    </dialog>
  )
}
