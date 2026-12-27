import { useQuery } from '@tanstack/react-query'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'

export type Quest = Schemas['QuestResponse']

/** All quests that can still come up, newest first. */
export function useQuests() {
  return useQuery({ queryKey: ['quests'], queryFn: () => request(api.GET('/api/quests')) })
}
