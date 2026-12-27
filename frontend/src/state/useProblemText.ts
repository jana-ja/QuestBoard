import { useTranslation } from 'react-i18next'

import { ApiError } from '../api/request'

/** Returns a function that explains an error in the language of the user. */
export function useProblemText(): (error: Error) => string {
  const { t } = useTranslation(['texts', 'errors'])
  return (error) => {
    const problem = error instanceof ApiError ? error.problem : 'unexpected'
    return problem === 'connection' || problem === 'signed_out' || problem === 'unexpected'
      ? t(`problem.${problem}`)
      : t(`errors:${problem}`)
  }
}
