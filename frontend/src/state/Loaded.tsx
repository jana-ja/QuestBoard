import type { UseQueryResult } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import { ApiError } from '../api/request'
import { Button } from '../design/Button'
import { Sheet } from '../design/Sheet'

interface LoadedProps<T> {
  query: UseQueryResult<T>
  loading: string
  children: (data: T) => ReactNode
}

/** Shows the data of a query, or that it is loading, or what went wrong. */
export function Loaded<T>({ query, loading, children }: LoadedProps<T>) {
  if (query.data !== undefined) {
    // Also if refreshing failed: the last known state is better than none.
    return children(query.data)
  }
  if (query.isError) {
    return <Problem error={query.error} onRetry={() => void query.refetch()} />
  }
  return <p role="status">{loading}</p>
}

function Problem({ error, onRetry }: { error: Error; onRetry: () => void }) {
  const { t } = useTranslation(['texts', 'errors'])
  const problem = error instanceof ApiError ? error.problem : 'unexpected'
  const text =
    problem === 'connection' || problem === 'unexpected'
      ? t(`problem.${problem}`)
      : t(`errors:${problem}`)

  return (
    <Sheet>
      <div role="alert">
        <h2>{t('problem.title')}</h2>
        <p>{text}</p>
      </div>
      <Button onClick={onRetry}>{t('problem.retry')}</Button>
    </Sheet>
  )
}
