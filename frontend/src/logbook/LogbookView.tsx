import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { Seal } from '../design/Seal'
import { Sheet } from '../design/Sheet'
import { formatDay } from '../i18n'
import { View } from '../layout/View'
import { Loaded } from '../state/Loaded'
import styles from './LogbookView.module.css'

/** For now only an overview. Details and completing follow with #72. */
export function LogbookView() {
  const { t } = useTranslation()
  const logbook = useQuery({
    queryKey: ['logbook'],
    queryFn: () => request(api.GET('/api/logbook')),
  })
  return (
    <View title={t('nav.logbook')}>
      <Loaded query={logbook} loading={t('logbook.loading')}>
        {({ open, done_today }) => (
          <Sheet>
            <section>
              <h2>{t('logbook.open')}</h2>
              {open.length === 0 ? (
                <p>{t('logbook.open_empty')}</p>
              ) : (
                <ul>
                  {open.map((entry) => (
                    <Entry key={entry.instance_id} entry={entry} />
                  ))}
                </ul>
              )}
            </section>
            <section>
              <h2>{t('logbook.done')}</h2>
              <p>{t('logbook.done_count', { count: done_today.length })}</p>
            </section>
          </Sheet>
        )}
      </Loaded>
    </View>
  )
}

function Entry({ entry }: { entry: Schemas['LogbookEntry'] }) {
  const { t } = useTranslation()
  return (
    <li className={styles.entry}>
      {entry.is_main && <Seal label={t('logbook.main')} />}
      <div>
        <h3>{entry.name}</h3>
        {entry.due_date !== null && (
          <p className={styles.soft}>{t('logbook.due', { day: formatDay(entry.due_date) })}</p>
        )}
      </div>
    </li>
  )
}
