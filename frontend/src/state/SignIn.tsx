import { useTranslation } from 'react-i18next'

import { ApiError } from '../api/request'

/**
 * The way to the password of the site, if that is what is missing. Not a link within the
 * app: the browser has to load this address from the server, which then asks for it.
 */
export function SignIn({ error }: { error: Error }) {
  const { t } = useTranslation()
  if (!(error instanceof ApiError) || error.problem !== 'site_password') {
    return null
  }
  return <a href="/login">{t('problem.sign_in')}</a>
}
