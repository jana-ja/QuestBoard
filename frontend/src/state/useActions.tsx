import { useMutation, useMutationState, useQueryClient } from '@tanstack/react-query'
import type { ReactNode } from 'react'

import { useShowNews } from './newsContext'
import { ProblemText } from './ProblemText'
import { useRefresh } from './useRefresh'

/** Every action belongs to one quest, in the board or logbook to one appearance of it. */
interface AboutEntry {
  entry: { instance_id: string } | { id: string }
}

const MUTATION_KEY = ['action']

function idOf(entry: AboutEntry['entry']): string {
  return 'instance_id' in entry ? entry.instance_id : entry.id
}

function idIn(mutation: { state: { variables: unknown } }): string {
  return idOf((mutation.state.variables as AboutEntry).entry)
}

/**
 * Runs actions and keeps what is shown in line with the server. `tell` says what to
 * show when an action has worked, null for nothing. It gets the answer of the server.
 */
export function useActions<Action extends AboutEntry, Answer>(
  run: (action: Action) => Promise<Answer>,
  tell: (action: Action, answer: Answer) => ReactNode,
) {
  const queryClient = useQueryClient()
  const showNews = useShowNews()
  const refresh = useRefresh()

  const { mutate } = useMutation({
    mutationKey: MUTATION_KEY,
    mutationFn: run,
    onMutate: () => showNews(null),
    onSuccess: (answer, action) => showNews(tell(action, answer)),
    onError: (error) => showNews(<ProblemText error={error} />),
    // Whether it worked or not: show what the server says now. The action counts as
    // running until then, so nobody can click on something outdated.
    onSettled: refresh,
  })

  const busy = useMutationState({
    filters: { mutationKey: MUTATION_KEY, status: 'pending' },
    select: idIn,
  })

  function act(action: Action) {
    // A second click can come before the button is drawn as disabled.
    const isRunning = queryClient.isMutating({
      mutationKey: MUTATION_KEY,
      predicate: (mutation) => idIn(mutation) === idOf(action.entry),
    })
    if (!isRunning) {
      mutate(action)
    }
  }

  return {
    act,
    isBusy: (entry: AboutEntry['entry']) => busy.includes(idOf(entry)),
  }
}
