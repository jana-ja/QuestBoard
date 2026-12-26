import { useTranslation } from 'react-i18next'

import { daysBetween, formatDay } from '../i18n'
import { Fact } from '../quest/facts'
import type { LogbookEntry } from './useLogbookActions'

/** Until when, and since when. All days come from the server, also what "today" is. */
export function TimeFacts({ entry, today }: { entry: LogbookEntry; today: string }) {
  const { t } = useTranslation()
  const age = daysBetween(entry.accepted_on, today)
  return (
    <>
      <Due entry={entry} today={today} />
      {entry.available_until !== null && (
        <Fact tone="soft">
          {entry.available_until === today
            ? t('logbook.available_today')
            : t('logbook.available', { day: formatDay(entry.available_until) })}
        </Fact>
      )}
      {age > 0 && <Fact tone="soft">{t('logbook.age', { count: age })}</Fact>}
    </>
  )
}

function Due({ entry, today }: { entry: LogbookEntry; today: string }) {
  const { t } = useTranslation()
  if (entry.due_date === null) {
    return null
  }
  const days = daysBetween(today, entry.due_date)
  if (entry.is_overdue) {
    return (
      <Fact tone="alarm" icon="flag">
        {t('logbook.overdue', { count: -days })}
      </Fact>
    )
  }
  if (days === 0) {
    return <Fact tone="soft">{t('logbook.due_today')}</Fact>
  }
  if (days === 1) {
    return <Fact tone="soft">{t('logbook.due_tomorrow')}</Fact>
  }
  return <Fact tone="soft">{t('logbook.due', { day: formatDay(entry.due_date) })}</Fact>
}
