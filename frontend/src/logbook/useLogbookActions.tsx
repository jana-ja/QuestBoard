import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { useActions } from '../state/useActions'
import { Told } from './Told'

export type LogbookEntry = Schemas['LogbookEntry']

const calls = {
  complete: (path: { instance_id: string }) =>
    request(api.POST('/api/instances/{instance_id}/complete', { params: { path } })),
  return: (path: { instance_id: string }) =>
    request(api.POST('/api/instances/{instance_id}/return', { params: { path } })),
  reopen: (path: { instance_id: string }) =>
    request(api.POST('/api/instances/{instance_id}/reopen', { params: { path } })),
}

export interface Action {
  type: keyof typeof calls
  entry: LogbookEntry
}

/** What can be done with the quests in the logbook. */
export function useLogbookActions() {
  const { act, isBusy } = useActions(run, (action: Action) => (
    <Told action={action} onUndo={undo} />
  ))
  function undo(entry: LogbookEntry): void {
    act({ type: 'reopen', entry })
  }
  return { act, isBusy }
}

function run({ type, entry }: Action): Promise<unknown> {
  return calls[type]({ instance_id: entry.instance_id })
}
