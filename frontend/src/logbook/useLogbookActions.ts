import { useMutation, useMutationState, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'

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

type News = { type: 'done'; action: Action } | { type: 'refused'; error: Error }

const MUTATION_KEY = ['logbook-action']
const NEWS_MILLISECONDS = 8000

/** What can be done with the quests in the logbook, and what came of it last. */
export function useLogbookActions() {
  const queryClient = useQueryClient()
  const [news, setNews] = useState<News | null>(null)

  const { mutate } = useMutation({
    mutationKey: MUTATION_KEY,
    mutationFn: async ({ type, entry }: Action) => {
      await calls[type]({ instance_id: entry.instance_id })
    },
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
    select: (mutation) => (mutation.state.variables as Action).entry.instance_id,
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
    act: (type: Action['type'], entry: LogbookEntry) => mutate({ type, entry }),
    isBusy: (entry: LogbookEntry) => busy.includes(entry.instance_id),
  }
}
