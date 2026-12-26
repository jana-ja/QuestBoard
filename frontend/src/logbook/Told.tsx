import { useTranslation } from 'react-i18next'

import { Button } from '../design/Button'
import type { Action, LogbookEntry } from './useLogbookActions'

interface ToldProps {
  action: Action
  onUndo: (entry: LogbookEntry) => void
}

/** Tells what an action in the logbook has done. */
export function Told({ action: { type, entry }, onUndo }: ToldProps) {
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
      return t('logbook.returned', { name: entry.name })
    case 'reopen':
      return null // it is back in the list, that says enough
  }
}
