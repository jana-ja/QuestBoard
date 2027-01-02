import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { Scales } from '../design/Scales'
import styles from './Balance.module.css'

/** If today's offers already lean the other way, it says so: that explains the board. */
function textFor({ state, board_helps }: Schemas['BalanceResponse']) {
  return board_helps && (state === 'balance.work_heavy' || state === 'balance.fun_heavy')
    ? (`${state}.board` as const)
    : state
}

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
          <p>{t(textFor(data))}</p>
        </>
      )}
      {/* Nothing else depends on it, so it does not get in the way. */}
      {!data && isError && <p>{t('balance.problem')}</p>}
    </div>
  )
}
