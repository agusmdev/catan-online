import { t } from '@/i18n/es'
import { ApiError } from '@/lib/api-client'

/** The server refused the link itself: trying again with it is no use. */
export const isDeadLink = (error: unknown) =>
  error instanceof ApiError && error.code === 'invalid_token'

/** In place of what the link was for. It stays, unlike a toast. */
export function DeadLink({ text }: { text: string }) {
  return (
    <div role="alert">
      <h1 className="text-3xl">{t.auth.deadLink.title}</h1>
      <p className="mt-2">{text}</p>
    </div>
  )
}
