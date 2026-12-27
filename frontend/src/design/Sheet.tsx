import type { ReactNode } from 'react'

import styles from './Sheet.module.css'

interface SheetProps {
  /** Hangs on the wood with a pin, like a note. */
  pinned?: boolean
  children: ReactNode
}

/** A large sheet of paper. It grows with its content. */
export function Sheet({ pinned = false, children }: SheetProps) {
  return <div className={pinned ? `${styles.sheet} ${styles.pinned}` : styles.sheet}>{children}</div>
}
