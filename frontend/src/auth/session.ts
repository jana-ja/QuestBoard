import { useQuery, type QueryClient } from '@tanstack/react-query'

import { api, type Schemas } from '../api/client'
import { ApiError, request } from '../api/request'

/** Why the login page is there. Without a reason: nobody was signed in before. */
export type SignedOutReason = 'signed_out' | 'expired' | 'not_saved'

type Access =
  | { user: Schemas['MeResponse'] }
  | { user: null; reason: SignedOutReason | null }

const ACCESS = ['access']

export function isSignedOut(error: unknown): boolean {
  return error instanceof ApiError && error.problem === 'auth.signed_out'
}

/**
 * Who is signed in. It is asked again whenever somebody comes back to the app, so it also
 * notices that the session has ended meanwhile.
 */
export function useAccess() {
  return useQuery({
    queryKey: ACCESS,
    // Without a connection the views say so themselves. Do not let them wait.
    retry: false,
    queryFn: async ({ client }): Promise<Access> => {
      try {
        return { user: await request(api.GET('/api/auth/me')) }
      } catch (error) {
        if (!isSignedOut(error)) {
          throw error
        }
        const before = client.getQueryData<Access>(ACCESS)
        if (before?.user) {
          return { user: null, reason: 'expired' }
        }
        return before ?? { user: null, reason: null }
      }
    },
  })
}

/** Shows the app or the login page. An answer that is still on its way no longer counts. */
export async function setAccess(client: QueryClient, access: Access) {
  await client.cancelQueries({ queryKey: ACCESS })
  client.setQueryData<Access>(ACCESS, access)
}

/** The API has refused something because there is no session any more. */
export async function endSession(client: QueryClient, reason: SignedOutReason) {
  if (client.getQueryData<Access>(ACCESS)?.user !== null) {
    await setAccess(client, { user: null, reason })
  }
}

/** Nothing of what was shown may stay, the next one to sign in can be somebody else. */
export function forgetEverything(client: QueryClient) {
  client.removeQueries({ predicate: ({ queryKey }) => queryKey[0] !== ACCESS[0] })
}
