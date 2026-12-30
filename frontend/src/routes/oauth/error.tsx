import { createFileRoute, Link } from '@tanstack/react-router'
import { Gate } from '@/components/Gate'
import { buttonVariants } from '@/components/ui/button'
import { useAuth } from '@/contexts/AuthContext'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

// Codes sent by the backend's OAuth callback (`/oauth/error?error=<code>`) and by the
// /oauth/callback route: its own, and the general ones of the backend.
const MESSAGES = new Map<string, string>([
  ...Object.entries(t.errors.byCode),
  ...Object.entries(t.auth.oauth.errors),
])

export const Route = createFileRoute('/oauth/error')({
  validateSearch: (search: Record<string, unknown>): { error?: string } => ({
    error: typeof search['error'] === 'string' ? search['error'] : undefined,
  }),
  head: pageHead(t.auth.oauth.failedTitle),
  component: OAuthError,
})

function OAuthError() {
  const { error } = Route.useSearch()
  // Somebody who is still signed in, such as a guest, goes on with what they have.
  const { isAuthenticated } = useAuth()
  return (
    <Gate>
      <div className="p-4 py-5 sm:p-6">
        <h1 className="text-3xl">{t.auth.oauth.failedTitle}</h1>
        <p className="mt-2">{(error && MESSAGES.get(error)) || t.auth.oauth.unknownError}</p>
        <Link
          to={isAuthenticated ? '/home' : '/login'}
          className={buttonVariants({ className: 'mt-5 max-sm:w-full' })}
        >
          {isAuthenticated ? t.errors.notFound.backHome : t.auth.oauth.backToSignIn}
        </Link>
        {error && (
          <p className="mt-5 text-xs text-muted-foreground">
            {t.auth.oauth.errorCode} <code>{error}</code>
          </p>
        )}
      </div>
    </Gate>
  )
}
