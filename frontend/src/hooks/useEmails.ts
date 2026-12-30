import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, forgetEndedSession } from '@/lib/api-client'
import { API } from '@/lib/api-endpoints'
import { queryKeys } from '@/lib/query-keys'
import type { Emails } from '@/types/auth'

/** Whether this server sends emails. Undefined until it says so. */
export function useSendsEmails(): boolean | undefined {
  const { data } = useQuery({
    queryKey: queryKeys.emails,
    queryFn: () => api.get<Emails>(API.AUTH.EMAILS),
    // It changes only when the server starts again with other settings.
    staleTime: Infinity,
  })
  return data?.are_on
}

/** Sends the link that confirms the player's address again. */
export function useSendConfirmation() {
  return useMutation({ mutationFn: () => api.post(API.AUTH.EMAIL_VERIFY, {}) })
}

/** `token`: from the link in the email. */
export function useConfirmEmail() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (token: string) => api.post(API.AUTH.EMAIL_CONFIRM, { token }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.users.all }),
  })
}

/** Asks for a link to choose another password. The answer never tells who has an account. */
export function useRequestPasswordReset() {
  return useMutation({
    mutationFn: (email: string) => api.post(API.AUTH.PASSWORD_RESET, { email }),
  })
}

export function useResetPassword() {
  return useMutation({
    mutationFn: (data: { token: string; new_password: string }) =>
      api.post(API.AUTH.PASSWORD_CONFIRM, data),
    // It ended every session of the account.
    onSuccess: forgetEndedSession,
  })
}
