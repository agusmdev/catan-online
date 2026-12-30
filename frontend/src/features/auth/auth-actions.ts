import { type NavigateOptions } from '@tanstack/react-router'
import { api } from '@/lib/api-client'
import { toastApiError } from '@/lib/error-handler'
import type { AuthSessionResponse } from '@/types/auth'

export interface AuthSubmitMessages {
  errorMessage: string
}

/**
 * Core auth submit logic — a framework-agnostic orchestrator used by the
 * useAuthSubmit hook.
 *
 * Handles the api.post → login → navigate sequence. On failure the
 * error is surfaced via toastApiError AND re-thrown so callers (e.g.
 * useAuthSubmit / useMutation) can observe rejection and react accordingly.
 * Lives in features/auth/ (not hooks/) because it is a plain async function
 * that uses no React APIs.
 */
export async function executeAuthSubmit(
  endpoint: string,
  payload: Record<string, unknown>,
  deps: {
    login: (token: string) => void
    navigate: (opts: NavigateOptions) => Promise<void>
    messages: AuthSubmitMessages
    redirect: NavigateOptions
  }
): Promise<void> {
  try {
    const result = await api.post<AuthSessionResponse>(endpoint, payload)
    deps.login(result.id)
    // Until the next page is here, the form is still busy.
    await deps.navigate(deps.redirect)
  } catch (err) {
    toastApiError(err, deps.messages.errorMessage)
    throw err
  }
}
