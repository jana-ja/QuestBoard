import { useQueryClient } from '@tanstack/react-query'

/** Returns a function that loads again everything that an action can change. */
export function useRefresh() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all(
      ['logbook', 'board', 'quests', 'loggable-days', 'hero', 'balance'].map((key) =>
        queryClient.invalidateQueries({ queryKey: [key] }),
      ),
    )
}
