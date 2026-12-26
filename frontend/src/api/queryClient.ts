import { QueryClient } from '@tanstack/react-query'

import { ApiError } from './request'

export const queryClient = new QueryClient({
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
