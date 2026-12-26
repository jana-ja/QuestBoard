import { useMutation, useQueryClient, type UseMutationOptions } from '@tanstack/react-query'

type Options<Data, Variables> = UseMutationOptions<Data, Error, Variables> & {
  mutationKey: string[]
}

/**
 * Like useMutation, but only one at a time: a second click can come before the button
 * is drawn as disabled.
 */
export function useSingleMutation<Data, Variables>(options: Options<Data, Variables>) {
  const queryClient = useQueryClient()
  const mutation = useMutation(options)
  return {
    ...mutation,
    mutate: (variables: Variables) => {
      if (!queryClient.isMutating({ mutationKey: options.mutationKey })) {
        mutation.mutate(variables)
      }
    },
  }
}
