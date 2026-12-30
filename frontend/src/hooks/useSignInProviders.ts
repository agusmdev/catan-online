import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api-client'
import { API } from '@/lib/api-endpoints'
import { queryKeys } from '@/lib/query-keys'
import type { SignInProviders } from '@/types/auth'

/**
 * The providers this server can sign people in with. Empty until it says so, and if it cannot.
 * `isKnown`: the server answered, or cannot.
 */
export function useSignInProviders(): SignInProviders & { isKnown: boolean } {
  const { data, isPending } = useQuery({
    queryKey: queryKeys.signInProviders,
    queryFn: () => api.get<SignInProviders>(API.AUTH.OAUTH_PROVIDERS),
    // It changes only when the server starts again with other settings.
    staleTime: Infinity,
  })
  return { providers: data?.providers ?? [], isKnown: !isPending }
}
