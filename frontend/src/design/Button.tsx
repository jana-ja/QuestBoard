import type { ReactNode } from 'react'

import styles from './Button.module.css'

/** A button on paper, large enough for a thumb. */
export function Button({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return (
    <button type="button" className={styles.button} onClick={onClick}>
      {children}
    </button>
  )
}
