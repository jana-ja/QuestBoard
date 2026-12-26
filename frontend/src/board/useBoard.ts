import { useQuery } from '@tanstack/react-query'

import { api } from '../api/client'
import { request } from '../api/request'

export function useBoard() {
  return useQuery({ queryKey: ['board'], queryFn: () => request(api.GET('/api/board')) })
}
