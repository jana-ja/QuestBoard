import { useTranslation } from 'react-i18next'
import { NavLink, Outlet } from 'react-router'

import { Wood } from '../design/Wood'
import styles from './Layout.module.css'

/** The frame around every view. */
export function Layout() {
  const { t } = useTranslation()
  return (
    <Wood>
      <div className={styles.page}>
        <nav aria-label={t('nav.label')} className={styles.nav}>
          <NavLink to="/board">{t('nav.board')}</NavLink>
          <NavLink to="/logbook">{t('nav.logbook')}</NavLink>
        </nav>
        <Outlet />
      </div>
    </Wood>
  )
}
