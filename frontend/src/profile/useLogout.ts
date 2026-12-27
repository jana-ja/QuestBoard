import { useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router'

import { api } from '../api/client'
import { request } from '../api/request'
import { isSignedOut, setAccess } from '../auth/session'
import { useSingleMutation } from '../state/useSingleMutation'

/** Signs out here, or on every device. */
export function useLogout() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  return useSingleMutation({
    mutationKey: ['logout'],
    mutationFn: async (where: 'here' | 'everywhere') => {
      try {
        await request(
          where === 'here'
            ? api.POST('/api/auth/logout')
            : api.POST('/api/auth/logout-everywhere'),
        )
      } catch (error) {
        // The session had already ended, for example from another device.
        if (!isSignedOut(error)) {
          throw error
        }
      }
    },
    onSuccess: async () => {
      await setAccess(queryClient, { user: null, reason: 'signed_out' })
      // Whoever signs in next starts with the board and not with the profile.
      await navigate('/board', { replace: true })
    },
  })
}
