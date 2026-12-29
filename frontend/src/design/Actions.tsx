import type { ReactNode } from 'react'

import styles from './Actions.module.css'

/**
 * The buttons at the end of a dialog. The main thing to do comes last, so it is always at
 * the bottom right. Everything in here ends the dialog or saves, other buttons go above.
 */
export function Actions({ children }: { children: ReactNode }) {
  return <div className={styles.actions}>{children}</div>
}
