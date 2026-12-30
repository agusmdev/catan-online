import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { useAuth } from '@/contexts/AuthContext'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { executeAuthSubmit, type AuthSubmitMessages } from '@/features/auth/auth-actions'

export function useAuthSubmit<TPayload extends Record<string, unknown>>(
  endpoint: string,
  messages: AuthSubmitMessages,
  /** Where they wanted to go, from ?redirect=. */
  redirectTo = '/home'
) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { login } = useAuth()

  const mutation = useMutation<void, Error, TPayload>({
    mutationFn: (payload: TPayload) =>
      executeAuthSubmit(endpoint, payload, {
        login,
        navigate,
        messages,
        // `href`: the address can hold its own search, such as ?codigo=.
        redirect: { href: redirectTo },
      }),
    onSuccess: () => {
      queryClient.invalidateQueries()
    },
  })

  // One account for a double tap. `run` also swallows the rejection: executeAuthSubmit
  // has already surfaced the failure (toast), and callers hand this promise to
  // react-hook-form's handleSubmit, which rethrows into the DOM event.
  const { run, isRunning } = useOneAtATime(mutation.mutateAsync)
  return { submit: (payload: TPayload) => run(payload), isLoading: isRunning }
}
