import { toast } from 'sonner'
import { t } from '@/i18n/es'
import type { ErrorCode } from '@/i18n/es/errors'
import { ApiError, SESSION_EXPIRED_TOAST } from '@/lib/api-client'

/** Texts by error code that replace the general ones, for a screen that knows more. */
export type ErrorReasons = Partial<Record<ErrorCode, string>>

const byCode = new Map<string, string>(Object.entries(t.errors.byCode))
const byIssue = new Map<string, string>(Object.entries(t.errors.byIssue))
const fieldLabels = new Map<string, string>(Object.entries(t.errors.field))

/**
 * The text a player reads for an error. It depends only on the error's code and
 * issues: `error.message` is in English, for developers, and never shown.
 */
export function getErrorMessage(error: unknown, reasons: ErrorReasons = {}): string {
  if (!(error instanceof ApiError)) return t.errors.unknown
  const code = error.code ?? ''
  const reason = new Map(Object.entries(reasons)).get(code)
  if (reason) return reason
  const issues = error.issues ?? []
  const explained = issues.map(({ type }) => byIssue.get(type)).find(Boolean)
  if (explained) return explained
  // Name the fields only when the player knows them all.
  const labels = [...new Set(issues.map(({ field }) => fieldLabels.get(field)))]
  if (labels.length > 0 && labels.every(label => label !== undefined)) {
    return t.errors.checkFields(labels)
  }
  return byCode.get(code) ?? t.errors.unknown
}

/** They are in a running game, and nothing else can begin (WS-QUEUE-2). Lead them to it. */
export const isAlreadyPlaying = (error: unknown): boolean =>
  error instanceof ApiError && error.code === 'already_playing'

/** One error toast: `title` says what failed, the description says why. */
export function toastApiError(error: unknown, title: string, reasons?: ErrorReasons) {
  const sessionEnded = error instanceof ApiError && error.code === 'session_expired'
  toast.error(title, {
    description: getErrorMessage(error, reasons),
    // Replaces the toast the API client already shows for an ended session.
    ...(sessionEnded && { id: SESSION_EXPIRED_TOAST }),
  })
}
