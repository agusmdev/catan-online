import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '@/contexts/AuthContext'
import { api, ApiError } from '@/lib/api-client'
import { API } from '@/lib/api-endpoints'
import { queryKeys } from '@/lib/query-keys'
import type { Profile } from '@/types/friends'
import type { ChangeEmailData, ChangePasswordData, UpdateUserData, User } from '@/types/user'

const isOutage = (error: Error) =>
  error instanceof ApiError && (error.status === 0 || error.status >= 500)

/**
 * The signed-in user. Nothing is asked, and `data` stays empty, while nobody is signed in.
 *
 * During an outage it keeps asking, so a page that needs the user recovers by itself. `error` says
 * meanwhile why there is no user, after a second try, and `retry` asks at once.
 */
export function useCurrentUser() {
  const { isAuthenticated } = useAuth()
  const queryClient = useQueryClient()
  const { data, error, failureCount, failureReason, refetch } = useQuery({
    queryKey: queryKeys.users.me(),
    queryFn: () => api.get<User>(API.USERS.ME),
    enabled: isAuthenticated,
    // Ask again on every visit and when the user comes back to the tab, so a
    // session that ended elsewhere sends them to /login.
    staleTime: 0,
    refetchOnWindowFocus: true,
    retry: (_, error) => isOutage(error),
    retryDelay: failures => (failures === 0 ? 1000 : 3000),
  })
  const retry = async () => {
    // Without this, `refetch` only joins the wait for the next try.
    await queryClient.cancelQueries({ queryKey: queryKeys.users.me() })
    await refetch()
  }
  return { data, error: data ? null : (error ?? (failureCount > 1 ? failureReason : null)), retry }
}

/** What everybody may know about a person: the name, the picture, and whether they are a guest. */
export function usePerson(userId: string) {
  return useQuery({
    queryKey: queryKeys.users.profile(userId),
    queryFn: () => api.get<Profile>(API.USERS.PROFILE(userId)),
  })
}

/** Changes the name or the avatar. The new account is on screen at once. */
export const useUpdateCurrentUser = () =>
  useUserMutation((data: UpdateUserData) => api.patch<User>(API.USERS.ME, data))

/** Changes the email, and ends the other sessions. */
export const useChangeEmail = () =>
  useUserMutation((data: ChangeEmailData) => api.put<User>(API.USERS.EMAIL, data))

function useUserMutation<Data>(mutationFn: (data: Data) => Promise<User>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn,
    onSuccess: user => {
      queryClient.setQueryData(queryKeys.users.me(), user)
      return queryClient.invalidateQueries({ queryKey: queryKeys.users.all })
    },
  })
}

/** Changes the password, and ends the other sessions. */
export function useChangePassword() {
  return useMutation({
    mutationFn: (data: ChangePasswordData) => api.put<void>(API.USERS.PASSWORD, data),
  })
}

export function useLogoutOthers() {
  return useMutation({ mutationFn: () => api.post(API.AUTH.LOGOUT_OTHERS, {}) })
}

/** `password`: the account's own, if it has one. */
export function useDeleteCurrentUser() {
  return useMutation({
    mutationFn: (password?: string) =>
      api.delete(API.USERS.ME, password === undefined ? undefined : { password }),
  })
}
