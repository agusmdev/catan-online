import { useEffect, useRef } from 'react'
import { Gate } from '@/components/Gate'
import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { useAuth } from '@/contexts/AuthContext'
import { takeSignInTicket } from '@/features/auth/oauth'
import { safeRedirect } from '@/features/auth/redirect'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

/**
 * Last step of the OAuth sign-in. The backend finishes the provider handshake and redirects here
 * with the new session: /oauth/callback#session=<session id>&ticket=<ours>&redirect=<path>. It is after
 * the "#" because browsers send that part to no server.
 */
export const Route = createFileRoute('/oauth/callback')({
  // The session goes to localStorage, which exists only in the browser.
  ssr: false,
  head: pageHead(t.auth.signIn),
  component: OAuthCallback,
})

function OAuthCallback() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const done = useRef(false)

  // In an effect, not in beforeLoad: a redirect during hydration makes the
  // client render a different page than the server sent.
  useEffect(() => {
    // React's strict mode runs effects twice, and a sign-in counts once.
    if (done.current) return
    done.current = true
    const result = new URLSearchParams(window.location.hash.slice(1))
    const session = result.get('session')
    // replace: keep the session id out of the browser history.
    if (!takeSignInTicket(result.get('ticket')) || !session) {
      navigate({ to: '/oauth/error', search: { error: 'missing_session' }, replace: true })
      return
    }
    login(session)
    navigate({ href: safeRedirect(result.get('redirect')) ?? '/home', replace: true })
  }, [login, navigate])

  return (
    <Gate>
      <p className="p-6 text-center">{t.auth.oauth.signingIn}</p>
    </Gate>
  )
}
