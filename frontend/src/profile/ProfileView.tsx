import { useTranslation } from 'react-i18next'

import { ApiError } from '../api/request'
import { useAccess } from '../auth/session'
import { Button } from '../design/Button'
import { Notice } from '../design/Notice'
import { Sheet } from '../design/Sheet'
import { View } from '../layout/View'
import { Loaded } from '../state/Loaded'
import { ProblemText } from '../state/ProblemText'
import { DaySettings } from './DaySettings'
import { GuildRanks } from './GuildRanks'
import styles from './ProfileView.module.css'
import { useLogout } from './useLogout'

/** About the user: what they have achieved, and below it the settings. */
export function ProfileView() {
  const { t } = useTranslation()
  const access = useAccess()
  return (
    <View title={t('nav.profile')}>
      <div className={styles.view}>
        <GuildRanks />
        <DaySettings />
        <Loaded query={access} loading={t('login.loading')}>
          {({ user }) => user && <Account username={user.username} />}
        </Loaded>
      </div>
    </View>
  )
}

function Account({ username }: { username: string }) {
  const { t } = useTranslation()
  const logout = useLogout()
  return (
    <Sheet>
      <h2>{t('profile.signed_in_as', { name: username })}</h2>
      <div className={styles.part}>
        <p>{t('profile.logout_hint')}</p>
        <Button disabled={logout.isPending} onClick={() => logout.mutate('here')}>
          {t('profile.logout')}
        </Button>
      </div>
      <div className={styles.part}>
        <p>{t('profile.logout_everywhere_hint')}</p>
        <Button quiet disabled={logout.isPending} onClick={() => logout.mutate('everywhere')}>
          {t('profile.logout_everywhere')}
        </Button>
      </div>
      <Notice inPlace>{logout.isError && <LogoutProblem error={logout.error} />}</Notice>
    </Sheet>
  )
}

function LogoutProblem({ error }: { error: Error }) {
  const { t } = useTranslation()
  const isOffline = error instanceof ApiError && error.problem === 'connection'
  return (
    <span>
      {t('profile.logout_failed')}{' '}
      {isOffline ? t('profile.logout_offline') : <ProblemText error={error} />}
    </span>
  )
}
