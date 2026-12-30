import { createFileRoute, Link } from '@tanstack/react-router'
import { buttonVariants } from '@/components/ui/button'
import { Gate } from '@/components/Gate'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { GoogleSignIn } from '@/features/auth/GoogleSignIn'
import { redirectSearch } from '@/features/auth/redirect'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useSignInProviders } from '@/hooks/useSignInProviders'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'
import { cn } from '@/lib/utils'

export const Route = createFileRoute('/register')({
  validateSearch: redirectSearch,
  head: pageHead(t.auth.signUp),
  component: Register,
})

/** A new account, only with Google. For a guest, the same account with an email: the games stay. */
function Register() {
  const { redirect } = Route.useSearch()
  const { data: user } = useCurrentUser()
  const { providers, isKnown } = useSignInProviders()
  const guest = user?.is_guest ? user : null
  const isOff = isKnown && !providers.includes('google')

  return (
    <Gate>
      <div className="p-4 py-5 sm:p-6">
        <h1 className="text-3xl">{guest ? t.auth.register.guestTitle : t.auth.register.title}</h1>
        {guest && (
          <div className="mt-3 flex items-center gap-3">
            <PlayerAvatar
              name={guest.display_name}
              avatar={guest.avatar}
              large
              className="size-14"
            />
            <div className="min-w-0">
              <p className="truncate text-lg font-bold">{guest.display_name}</p>
              <p className="text-sm text-muted-foreground">{t.auth.register.guestText}</p>
            </div>
          </div>
        )}
        <p className="mt-3 text-muted-foreground">
          {isOff ? t.auth.register.off : t.auth.register.text}
        </p>
        {/* It keeps its place until the server says that the button works. */}
        <div className={cn('mt-4', !isOff && 'min-h-touch')}>
          <GoogleSignIn redirect={redirect} keepGuest isOnlyWay />
        </div>
        <p className="mt-2 flex flex-wrap items-center gap-x-1 text-sm">
          {t.auth.register.haveAccount}
          <Link
            to="/login"
            search={{ redirect }}
            className={cn(buttonVariants({ variant: 'link' }), 'px-1 text-sm')}
          >
            {t.auth.signIn}
          </Link>
        </p>
      </div>
    </Gate>
  )
}
