import { useTranslation } from 'react-i18next'

import type { Schemas } from '../api/client'
import { Button } from '../design/Button'
import type { Action, LogbookEntry } from './useLogbookActions'

interface ToldProps {
  action: Action
  /** Only after returning a quest. */
  returnedTo?: Schemas['ReturnedTo']
  onUndo: (entry: LogbookEntry) => void
}

/** Tells what an action in the logbook has done. */
export function Told({ action: { type, entry }, returnedTo, onUndo }: ToldProps) {
  const { t } = useTranslation()
  switch (type) {
    case 'complete':
      return (
        <>
          {t('logbook.completed', { name: entry.name })}
          <Button onClick={() => onUndo(entry)}>{t('undo')}</Button>
        </>
      )
    case 'return':
      return t(returnedTo === 'pool' ? 'logbook.returned_to_pool' : 'logbook.returned', {
        name: entry.name,
      })
    case 'reopen':
      return null // it is back in the list, that says enough
  }
}
