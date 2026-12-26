import type { ReactNode } from 'react'

import styles from './Wood.module.css'

/** The wooden board that everything hangs on. */
export function Wood({ children }: { children: ReactNode }) {
  return <div className={styles.wood}>{children}</div>
}
