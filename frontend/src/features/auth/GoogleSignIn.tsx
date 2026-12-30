import { GoogleLogo } from '@/components/GoogleLogo'
import { useAuth } from '@/contexts/AuthContext'
import { newSignInTicket } from '@/features/auth/oauth'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useSignInProviders } from '@/hooks/useSignInProviders'
import { t } from '@/i18n/es'
import { API } from '@/lib/api-endpoints'
import { getConfig } from '@/lib/config'

/**
 * "Continuar con Google", only on a server where it works. A guest takes the account and the games
 * along. `keepGuest`: if that Google account already has a player here, stay a guest and say so.
 *
 * A form and not a request: the browser itself has to go to the server, for its cookie, and on to
 * Google. The session goes in the body, so it is in no address.
 */
export function GoogleSignIn({
  redirect,
  keepGuest = false,
  isOnlyWay = false,
}: {
  redirect?: string
  keepGuest?: boolean
  /** There is no form above it: no "or". */
  isOnlyWay?: boolean
}) {
  const { providers } = useSignInProviders()
  const { token, isAuthenticated } = useAuth()
  const { data: user } = useCurrentUser()
  if (!providers.includes('google')) return null

  return (
    <form
      method="post"
      action={`${getConfig().apiBaseUrl}${API.AUTH.OAUTH_START('google')}`}
      onSubmit={event => {
        const ticket = event.currentTarget.elements.namedItem('ticket') as HTMLInputElement
        ticket.value = newSignInTicket()
      }}
    >
      <input type="hidden" name="ticket" />
      {user?.is_guest && token && <input type="hidden" name="session" value={token} />}
      {keepGuest && <input type="hidden" name="keep_guest" value="true" />}
      {redirect && <input type="hidden" name="redirect" value={redirect} />}
      {!isOnlyWay && (
        <p className="my-3 flex items-center gap-3 text-sm text-muted-foreground before:h-px before:flex-1 before:bg-line after:h-px after:flex-1 after:bg-line">
          {t.auth.oauth.or}
        </p>
      )}
      {/* The colours, the letter and the logo are Google's rules: see tokens.css. */}
      <button
        type="submit"
        // Until we know whether this is a guest, who would lose the games.
        disabled={isAuthenticated && !user}
        className="focus-ring flex min-h-touch w-full items-center justify-center gap-2.5 rounded-md border border-google-line bg-google px-3 py-1 font-google text-base font-medium text-on-google shadow-chip transition-[box-shadow,transform] duration-press ease-out hover:shadow-panel disabled:cursor-progress motion-safe:active:scale-[0.97]"
      >
        <GoogleLogo className="size-5 shrink-0" />
        {t.auth.oauth.google}
      </button>
    </form>
  )
}
