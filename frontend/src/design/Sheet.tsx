import type { ReactNode } from 'react'

import styles from './Sheet.module.css'

/** A large sheet of paper. It grows with its content. */
export function Sheet({ children }: { children: ReactNode }) {
  return <div className={styles.sheet}>{children}</div>
}
