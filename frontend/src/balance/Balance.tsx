import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'

import { api } from '../api/client'
import { request } from '../api/request'
import { Scales } from '../design/Scales'
import styles from './Balance.module.css'

/** Shows whether work or fun has the upper hand, as a picture and in words. */
export function Balance() {
  const { t } = useTranslation()
  const { data, isError } = useQuery({
    queryKey: ['balance'],
    queryFn: () => request(api.GET('/api/balance')),
  })
  return (
    // Has its height from the beginning, so nothing jumps.
    <div className={styles.balance}>
      {data && (
        <>
          <Scales
            tilt={data.tilt}
            left={{ icon: 'sword', fill: data.work }}
            right={{ icon: 'lute', fill: data.fun }}
          />
          <p>{t(data.state)}</p>
        </>
      )}
      {/* Nothing else depends on it, so it does not get in the way. */}
      {!data && isError && <p>{t('balance.problem')}</p>}
    </div>
  )
}
