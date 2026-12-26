import type { ReactNode } from 'react'

import styles from './Notice.module.css'

/**
 * A strip at the bottom of the screen that tells what just happened. Render it all the
 * time, empty or not: screen readers only announce changes inside of it.
 */
export function Notice({ children }: { children?: ReactNode }) {
  return (
    <div role="status" className={styles.place}>
      {children && <div className={styles.notice}>{children}</div>}
    </div>
  )
}
