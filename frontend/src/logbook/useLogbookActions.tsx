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

type Answer = LogbookEntry | Schemas['CompletedEntry'] | Schemas['ReturnResponse']

export interface Action {
  type: keyof typeof calls
  entry: LogbookEntry
  /** Where it was in the list. */
  place?: number
}

/**
 * What can be done with the quests in the logbook. `onDone` runs when the server has
 * confirmed an action, before the logbook is loaded again.
 */
export function useLogbookActions(onDone: (action: Action) => void) {
  async function run(action: Action): Promise<Answer> {
    const answer = await calls[action.type]({ instance_id: action.entry.instance_id })
    onDone(action)
    return answer
  }
  function tell({ type, entry }: Action, answer: Answer) {
    if (type === 'reopen') {
      return null // it is back in the list, that says enough
    }
    const returnedTo = 'returned_to' in answer ? answer.returned_to : undefined
    const promotions = 'promotions' in answer ? answer.promotions : undefined
    return (
      <Told
        type={type}
        entry={entry}
        returnedTo={returnedTo}
        promotions={promotions}
        onUndo={undo}
      />
    )
  }
  const { act, isBusy } = useActions(run, tell)
  function undo(entry: LogbookEntry): void {
    act({ type: 'reopen', entry })
  }
  return { act, isBusy }
}
