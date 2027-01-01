import { useTranslation } from 'react-i18next'
import { Outlet } from 'react-router'

import { QuickActions } from '../create/QuickActions'
import { Icon } from '../design/Icon'
import { useNoLeftoverDialog } from '../design/useBackCloses'
import { Wood } from '../design/Wood'
import { SelectionProvider } from '../overview/SelectionProvider'
import { UpdateOffer } from '../pwa/UpdateOffer'
import { useUpdate } from '../pwa/useUpdate'
import { News } from '../state/News'
import styles from './Layout.module.css'
import { ViewLink } from './ViewLink'

/** The frame around every view. */
export function Layout() {
  const { t } = useTranslation()
  const update = useUpdate()
  useNoLeftoverDialog()
  return (
    <Wood>
      <div className={styles.page}>
        <News standing={update.isReady && <UpdateOffer onLoad={update.load} />}>
          <div className={styles.top}>
            <nav aria-label={t('nav.label')} className={styles.nav}>
              <ViewLink to="/board">{t('nav.board')}</ViewLink>
              <ViewLink to="/logbook">{t('nav.logbook')}</ViewLink>
              <ViewLink to="/quests">{t('nav.quests')}</ViewLink>
              <ViewLink to="/profile" className={styles.profile}>
                <Icon name="person" />
                <span>{t('nav.profile')}</span>
              </ViewLink>
            </nav>
            <QuickActions />
          </div>
          <SelectionProvider>
            <Outlet />
          </SelectionProvider>
        </News>
      </div>
    </Wood>
  )
}
