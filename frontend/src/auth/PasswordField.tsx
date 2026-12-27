import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { Button } from '../design/Button'
import { TextField } from '../design/TextField'

interface PasswordFieldProps {
  value: string
  onChange: (value: string) => void
  error?: string
  readOnly?: boolean
}

/** The password can be shown, that helps with a long one on a phone. */
export function PasswordField(props: PasswordFieldProps) {
  const { t } = useTranslation()
  const [isShown, setIsShown] = useState(false)
  return (
    <TextField
      {...props}
      label={t('login.password')}
      type={isShown ? 'text' : 'password'}
      name="password"
      autoComplete="current-password"
      autoCapitalize="none"
      spellCheck={false}
      beside={
        <Button
          quiet
          label={t(isShown ? 'login.hide_password' : 'login.show_password')}
          onClick={() => setIsShown(!isShown)}
        >
          {t(isShown ? 'login.hide' : 'login.show')}
        </Button>
      }
    />
  )
}
