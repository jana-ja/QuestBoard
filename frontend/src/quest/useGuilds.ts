import { useQuery } from '@tanstack/react-query'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'

export type Guild = Schemas['Guild']
export type GuildBranch = Schemas['GuildBranch']

/** All guilds with their branches. They only change with a new version of the app. */
export function useGuilds() {
  return useQuery({
    queryKey: ['guilds'],
    queryFn: () => request(api.GET('/api/guilds')),
    staleTime: Infinity,
  })
}
