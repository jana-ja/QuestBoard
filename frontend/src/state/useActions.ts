import { useMutation, useMutationState, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

/** What came of the last action. */
export type News<Action> = { type: 'done'; action: Action } | { type: 'refused'; error: Error }

/** Every action belongs to one quest on the board or in the logbook. */
interface AboutInstance {
  entry: { instance_id: string }
}

const MUTATION_KEY = ['action']
const NEWS_MILLISECONDS = 8000

/** Runs actions and keeps what is shown in line with the server. */
export function useActions<Action extends AboutInstance>(run: (action: Action) => Promise<unknown>) {
  const queryClient = useQueryClient()
  const [news, setNews] = useState<News<Action> | null>(null)

  const { mutate } = useMutation({
    mutationKey: MUTATION_KEY,
    mutationFn: run,
    onMutate: () => setNews(null),
    onSuccess: (_, action) => setNews({ type: 'done', action }),
    onError: (error) => setNews({ type: 'refused', error }),
    // Whether it worked or not: show what the server says now. The action counts as
    // running until then, so nobody can click on something outdated.
    onSettled: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['logbook'] }),
        queryClient.invalidateQueries({ queryKey: ['board'] }),
      ]),
  })

  const busy = useMutationState({
    filters: { mutationKey: MUTATION_KEY, status: 'pending' },
    select: (mutation) => (mutation.state.variables as AboutInstance).entry.instance_id,
  })

  useEffect(() => {
    if (news === null) {
      return
    }
    const timer = setTimeout(() => setNews(null), NEWS_MILLISECONDS)
    return () => clearTimeout(timer)
  }, [news])

  return {
    news,
    act: (action: Action) => mutate(action),
    isBusy: (entry: AboutInstance['entry']) => busy.includes(entry.instance_id),
  }
}
