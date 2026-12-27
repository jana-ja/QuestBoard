import { useTranslation } from 'react-i18next'

import type { Schemas } from '../api/client'
import { Button } from '../design/Button'
import { useUndoLogging } from './useUndoLogging'

/** Tells that something was logged, and takes it back if it was a mistake. */
export function Logged({ entry }: { entry: Schemas['LogbookEntry'] }) {
  const { t } = useTranslation()
  const undoLogging = useUndoLogging()
  return (
    <>
      {t('log.logged', { name: entry.name })}
      <Button onClick={() => undoLogging(entry)}>{t('undo')}</Button>
    </>
  )
}
