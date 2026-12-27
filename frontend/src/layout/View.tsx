import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import styles from './Layout.module.css'

interface ViewProps {
  title: string
  /** Stands next to the heading. */
  beside?: ReactNode
  children: ReactNode
}

/** One view with its heading, also as the title of the browser tab. */
export function View({ title, beside, children }: ViewProps) {
  const { t } = useTranslation()
  const isAppName = title === t('app.name')
  return (
    <main className={styles.main}>
      <title>{isAppName ? title : t('app.title', { view: title })}</title>
      <div className={styles.heading}>
        <h1>{title}</h1>
        {beside}
      </div>
      {children}
    </main>
  )
}
