import { MutationCache, QueryCache, QueryClient } from '@tanstack/react-query'

import { endSession, isSignedOut } from '../auth/session'
import { ApiError } from './request'

export const queryClient: QueryClient = new QueryClient({
  // Whichever request notices first that the session has ended: it leads to the login page.
  queryCache: new QueryCache({
    onError: (error) => {
      if (isSignedOut(error)) {
        void endSession(queryClient, 'expired')
      }
    },
  }),
  mutationCache: new MutationCache({
    onError: (error) => {
      if (isSignedOut(error)) {
        void endSession(queryClient, 'not_saved')
      }
    },
  }),
  defaultOptions: {
    queries: {
      // By default a query waits silently while the device is offline. Try anyway,
      // so that the view can say what is wrong.
      networkMode: 'always',
      refetchOnReconnect: true,
      // Only a bad connection gets better by itself after a moment.
      retry: (failures, error) =>
        error instanceof ApiError && error.problem === 'connection' && failures < 2,
    },
    // Never save an action for later without saying so.
    mutations: { networkMode: 'always' },
  },
})
