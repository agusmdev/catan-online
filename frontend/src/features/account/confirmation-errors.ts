import { useEffect } from 'react'
import type { FieldPath, UseFormReturn } from 'react-hook-form'
import { t } from '@/i18n/es'
import { ApiError } from '@/lib/api-client'
import { toastApiError, type ErrorReasons } from '@/lib/error-handler'

const REFUSED = 'refused'

/** Shows why a change was refused: a wrong password at its field, the rest in a toast. */
export function showRefusal<T extends { password: string }>(
  form: UseFormReturn<T>,
  error: unknown,
  title: string,
  reasons?: ErrorReasons
) {
  if (error instanceof ApiError && error.code === 'wrong_password') {
    const field = 'password' as FieldPath<T>
    form.setError(field, { type: REFUSED, message: t.errors.byCode.wrong_password })
  } else {
    toastApiError(error, title, reasons)
  }
}

/** Puts the person back in a refused password. Not sooner: a disabled field takes no focus. */
export function useFocusOnRefusal<T extends { password: string }>(
  form: UseFormReturn<T>,
  isRunning: boolean
) {
  useEffect(() => {
    const field = 'password' as FieldPath<T>
    if (!isRunning && form.getFieldState(field).error?.type === REFUSED) form.setFocus(field)
  }, [form, isRunning])
}

/** The server wants a new sign-in with Google first. */
export const needsGoogle = (error: unknown) =>
  error instanceof ApiError && error.code === 'confirmation_required'
