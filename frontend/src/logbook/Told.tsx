import { useTranslation } from 'react-i18next'

import type { Schemas } from '../api/client'
import { Button } from '../design/Button'
import { Promotions } from '../quest/Promotions'
import type { Action, LogbookEntry } from './useLogbookActions'

interface ToldProps {
  /** Reopening has nothing to tell. An element that renders nothing would still be news. */
  type: Exclude<Action['type'], 'reopen'>
  entry: LogbookEntry
  /** Only after returning a quest. */
  returnedTo?: Schemas['ReturnedTo']
  /** Only after completing one. */
  promotions?: Schemas['PromotionResponse'][]
  onUndo: (entry: LogbookEntry) => void
}

/** Tells what an action in the logbook has done. */
export function Told({ type, entry, returnedTo, promotions = [], onUndo }: ToldProps) {
  const { t } = useTranslation()
  switch (type) {
    case 'complete':
      return (
        <>
          <div>
            <p>{t('logbook.completed', { name: entry.name })}</p>
            <Promotions promotions={promotions} />
          </div>
          <Button onClick={() => onUndo(entry)}>{t('undo')}</Button>
        </>
      )
    case 'return':
      return t(returnedTo === 'pool' ? 'logbook.returned_to_pool' : 'logbook.returned', {
        name: entry.name,
      })
  }
}
