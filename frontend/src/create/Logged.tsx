import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { Button } from '../design/Button'
import { useActions } from '../state/useActions'

/** Tells that something was logged, and takes it back if it was a mistake. */
export function Logged({ entry }: { entry: Schemas['LogbookEntry'] }) {
  const { t } = useTranslation()
  const { act } = useActions(undoLogging, () => t('log.undone', { name: entry.name }))
  return (
    <>
      {t('log.logged', { name: entry.name })}
      <Button onClick={() => act({ entry })}>{t('undo')}</Button>
    </>
  )
}

function undoLogging({ entry }: { entry: Schemas['LogbookEntry'] }) {
  return request(
    api.POST('/api/instances/{instance_id}/undo-logging', {
      params: { path: { instance_id: entry.instance_id } },
    }),
  )
}
