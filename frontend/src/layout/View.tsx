import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import styles from './Layout.module.css'

/** One view with its heading, also as the title of the browser tab. */
export function View({ title, children }: { title: string; children: ReactNode }) {
  const { t } = useTranslation()
  const isAppName = title === t('app.name')
  return (
    <main className={styles.main}>
      <title>{isAppName ? title : t('app.title', { view: title })}</title>
      <h1>{title}</h1>
      {children}
    </main>
  )
}
