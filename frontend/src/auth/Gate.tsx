import { useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { Outlet } from 'react-router'

import { Wood } from '../design/Wood'
import { LoginPage } from './LoginPage'
import { useAccess } from './session'

/**
 * Shows the views only to somebody who is signed in, otherwise the login page in their
 * place. The address stays the same, so signing in leads to where one wanted to go.
 */
export function Gate() {
  const { t } = useTranslation()
  const access = useAccess()
  useNoOldPages()

  if (access.data?.user === null) {
    return <LoginPage reason={access.data.reason} />
  }
  if (access.isPending) {
    return (
      <Wood>
        <p role="status">{t('login.loading')}</p>
      </Wood>
    )
  }
  // Also if it is unknown who is signed in, for example without a connection: then the
  // views explain what is wrong. The API protects the quests, not this component.
  return <Outlet />
}

/**
 * With "back" browsers can bring back a whole page as it was, from before signing out.
 * Load it again instead.
 */
function useNoOldPages() {
  useEffect(() => {
    function reloadOld(event: PageTransitionEvent) {
      if (event.persisted) {
        location.reload()
      }
    }
    window.addEventListener('pageshow', reloadOld)
    return () => window.removeEventListener('pageshow', reloadOld)
  }, [])
}
