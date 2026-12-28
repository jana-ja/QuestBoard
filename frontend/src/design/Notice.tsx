import { useEffect, useRef, type ReactNode } from 'react'

import styles from './Notice.module.css'

interface NoticeProps {
  /** Stands where it is, instead of on top of everything at the bottom of the window. */
  inPlace?: boolean
  children?: ReactNode
}

/**
 * A strip that tells what just happened. Render it all the time, empty or not: screen
 * readers only announce changes inside of it.
 */
export function Notice({ inPlace = false, children }: NoticeProps) {
  const strip = useRef<HTMLDivElement>(null)
  const isShown = Boolean(children)

  useEffect(() => {
    // A dialog can be longer than the screen of a phone.
    if (inPlace && isShown) {
      strip.current?.scrollIntoView({ block: 'nearest' })
    }
  }, [inPlace, isShown])

  return (
    <div role="status" className={inPlace ? styles.inPlace : styles.overlay}>
      {isShown && (
        <div ref={strip} className={styles.notice}>
          {children}
        </div>
      )}
    </div>
  )
}
