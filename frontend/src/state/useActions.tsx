import { useMutation, useMutationState, useQueryClient } from '@tanstack/react-query'
import type { ReactNode } from 'react'

import { useShowNews } from './newsContext'
import { ProblemText } from './ProblemText'
import { useRefresh } from './useRefresh'

/** Every action belongs to one quest on the board or in the logbook. */
interface AboutInstance {
  entry: { instance_id: string }
}

const MUTATION_KEY = ['action']

function instanceOf(mutation: { state: { variables: unknown } }): string {
  return (mutation.state.variables as AboutInstance).entry.instance_id
}

/**
 * Runs actions and keeps what is shown in line with the server. `tell` says what to
 * show when an action has worked, null for nothing.
 */
export function useActions<Action extends AboutInstance>(
  run: (action: Action) => Promise<unknown>,
  tell: (action: Action) => ReactNode,
) {
  const queryClient = useQueryClient()
  const showNews = useShowNews()
  const refresh = useRefresh()

  const { mutate } = useMutation({
    mutationKey: MUTATION_KEY,
    mutationFn: run,
    onMutate: () => showNews(null),
    onSuccess: (_, action) => showNews(tell(action)),
    onError: (error) => showNews(<ProblemText error={error} />),
    // Whether it worked or not: show what the server says now. The action counts as
    // running until then, so nobody can click on something outdated.
    onSettled: refresh,
  })

  const busy = useMutationState({
    filters: { mutationKey: MUTATION_KEY, status: 'pending' },
    select: instanceOf,
  })

  function act(action: Action) {
    // A second click can come before the button is drawn as disabled.
    const isRunning = queryClient.isMutating({
      mutationKey: MUTATION_KEY,
      predicate: (mutation) => instanceOf(mutation) === action.entry.instance_id,
    })
    if (!isRunning) {
      mutate(action)
    }
  }

  return {
    act,
    isBusy: (entry: AboutInstance['entry']) => busy.includes(entry.instance_id),
  }
}
