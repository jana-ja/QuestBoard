import { useTranslation } from 'react-i18next'
import { NavLink, Outlet } from 'react-router'

import { QuickActions } from '../create/QuickActions'
import { Icon } from '../design/Icon'
import { Wood } from '../design/Wood'
import { UpdateOffer } from '../pwa/UpdateOffer'
import { useUpdate } from '../pwa/useUpdate'
import { News } from '../state/News'
import styles from './Layout.module.css'

/** The frame around every view. */
export function Layout() {
  const { t } = useTranslation()
  const update = useUpdate()
  return (
    <Wood>
      <div className={styles.page}>
        <News standing={update.isReady && <UpdateOffer onLoad={update.load} />}>
          <div className={styles.top}>
            <nav aria-label={t('nav.label')} className={styles.nav}>
              <NavLink to="/board">{t('nav.board')}</NavLink>
              <NavLink to="/logbook">{t('nav.logbook')}</NavLink>
              <NavLink to="/quests">{t('nav.quests')}</NavLink>
              <NavLink to="/profile" className={styles.profile}>
                <Icon name="person" />
                <span>{t('nav.profile')}</span>
              </NavLink>
            </nav>
            <QuickActions />
          </div>
          <Outlet />
        </News>
      </div>
    </Wood>
  )
}
