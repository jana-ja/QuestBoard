import { useId, type ReactNode } from 'react'

import styles from './Book.module.css'

/**
 * An open book that fills its view, see `fills` in View. With enough space its size is
 * fixed and each page scrolls on its own. Otherwise the pages lie below each other and
 * the book grows with them.
 */
export function Book({ children }: { children: ReactNode }) {
  return <div className={styles.book}>{children}</div>
}

export function BookPage({ title, children }: { title: string; children: ReactNode }) {
  const titleId = useId()
  return (
    <section aria-labelledby={titleId} className={styles.page}>
      <h2 id={titleId}>{title}</h2>
      <div className={styles.content}>{children}</div>
    </section>
  )
}
