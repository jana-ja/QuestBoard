import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { ApiError, request } from '../api/request'
import { Button } from '../design/Button'
import { Icon } from '../design/Icon'
import { Notice } from '../design/Notice'
import { Sheet } from '../design/Sheet'
import { TextField } from '../design/TextField'
import { Wood } from '../design/Wood'
import { UpdateOffer } from '../pwa/UpdateOffer'
import { useUpdate } from '../pwa/useUpdate'
import { ProblemText } from '../state/ProblemText'
import { useSingleMutation } from '../state/useSingleMutation'
import styles from './LoginPage.module.css'
import { PasswordField } from './PasswordField'
import { forgetEverything, setAccess, type SignedOutReason } from './session'

// The API refuses longer names.
const USERNAME_LENGTH = 200

export function LoginPage({ reason }: { reason: SignedOutReason | null }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const update = useUpdate()

  // Only here, where no view is left that would load its data again right away.
  useEffect(() => forgetEverything(queryClient), [queryClient])

  return (
    <Wood>
      <title>{t('app.title', { view: t('login.submit') })}</title>
      <main className={styles.page}>
        <div className={styles.brand}>
          <Icon name="sword" />
          <h1>{t('app.name')}</h1>
          <Icon name="lute" />
        </div>
        <Sheet pinned>
          <LoginForm reason={reason} />
        </Sheet>
      </main>
      <Notice>{update.isReady && <UpdateOffer onLoad={update.load} />}</Notice>
    </Wood>
  )
}

function LoginForm({ reason }: { reason: SignedOutReason | null }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [isChecked, setIsChecked] = useState(false)

  const login = useSingleMutation({
    mutationKey: ['login'],
    mutationFn: (body: Schemas['LoginRequest']) => request(api.POST('/api/auth/login', { body })),
    onSuccess: (user) => setAccess(queryClient, { user }),
    gcTime: 0, // do not keep the password in memory
  })

  return (
    <form
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault()
        setIsChecked(true)
        if (username.trim() && password) {
          login.mutate({ username, password })
        }
      }}
    >
      <div className={styles.welcome}>
        <h2>{t('login.title')}</h2>
        <p>{t('login.text')}</p>
      </div>
      {/* Once an attempt has failed, that is the news. */}
      <Notice inPlace>{reason && !login.isError && t(`login.reason.${reason}`)}</Notice>
      <TextField
        label={t('login.username')}
        value={username}
        onChange={setUsername}
        error={isChecked && !username.trim() ? t('login.username_missing') : undefined}
        maxLength={USERNAME_LENGTH}
        readOnly={login.isPending}
        name="username"
        autoComplete="username"
        autoCapitalize="none"
        spellCheck={false}
      />
      <PasswordField
        value={password}
        onChange={setPassword}
        error={isChecked && !password ? t('login.password_missing') : undefined}
        readOnly={login.isPending}
      />
      <Notice inPlace>{login.isError && <LoginProblem error={login.error} />}</Notice>
      <Button submit wide disabled={login.isPending}>
        {t('login.submit')}
      </Button>
    </form>
  )
}

function LoginProblem({ error }: { error: Error }) {
  const { t } = useTranslation()
  if (error instanceof ApiError && error.retryAfterSeconds !== null) {
    return t('login.too_many_attempts', { count: Math.ceil(error.retryAfterSeconds / 60) })
  }
  return <ProblemText error={error} />
}
