import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { useActions } from '../state/useActions'

export type LogbookEntry = Schemas['LogbookEntry']

const calls = {
  complete: (path: { instance_id: string }) =>
    request(api.POST('/api/instances/{instance_id}/complete', { params: { path } })),
  return: (path: { instance_id: string }) =>
    request(api.POST('/api/instances/{instance_id}/return', { params: { path } })),
  reopen: (path: { instance_id: string }) =>
    request(api.POST('/api/instances/{instance_id}/reopen', { params: { path } })),
}

interface Action {
  type: keyof typeof calls
  entry: LogbookEntry
}

/** What can be done with the quests in the logbook. */
export function useLogbookActions() {
  return useActions(({ type, entry }: Action) => calls[type]({ instance_id: entry.instance_id }))
}
