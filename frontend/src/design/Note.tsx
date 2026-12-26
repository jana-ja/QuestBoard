import type { ReactNode } from 'react'

import styles from './Note.module.css'

/** Holds notes. As many next to each other as fit, two on a small phone. */
export function NoteGrid({ children }: { children: ReactNode }) {
  return <ul className={styles.grid}>{children}</ul>
}

/** A pinned piece of paper, only inside a NoteGrid. It grows with its content. */
export function Note({ tone, children }: { tone: 'cool' | 'warm'; children: ReactNode }) {
  return <li className={`${styles.note} ${styles[tone]}`}>{children}</li>
}
