import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { useActions } from '../state/useActions'

type LogbookEntry = Schemas['LogbookEntry']

/** Returns a function that takes back something that was logged by mistake. */
export function useUndoLogging() {
  const { t } = useTranslation()
  const { act } = useActions(undoLogging, ({ entry }) => t('log.undone', { name: entry.name }))
  return (entry: LogbookEntry) => act({ entry })
}

function undoLogging({ entry }: { entry: LogbookEntry }) {
  return request(
    api.POST('/api/instances/{instance_id}/undo-logging', {
      params: { path: { instance_id: entry.instance_id } },
    }),
  )
}
