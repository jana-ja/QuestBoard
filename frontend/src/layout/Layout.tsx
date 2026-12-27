import { useTranslation } from 'react-i18next'
import { NavLink, Outlet } from 'react-router'

import { QuickActions } from '../create/QuickActions'
import { Wood } from '../design/Wood'
import { News } from '../state/News'
import styles from './Layout.module.css'

/** The frame around every view. */
export function Layout() {
  const { t } = useTranslation()
  return (
    <Wood>
      <div className={styles.page}>
        <News>
          <div className={styles.top}>
            <nav aria-label={t('nav.label')} className={styles.nav}>
              <NavLink to="/board">{t('nav.board')}</NavLink>
              <NavLink to="/logbook">{t('nav.logbook')}</NavLink>
              <NavLink to="/quests">{t('nav.quests')}</NavLink>
            </nav>
            <QuickActions />
          </div>
          <Outlet />
        </News>
      </div>
    </Wood>
  )
}
