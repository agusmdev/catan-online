import { Link, useSearch } from '@tanstack/react-router'
import { buttonVariants } from '@/components/ui/button'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Skeleton } from '@/components/ui/skeleton'
import { Icon } from '@/components/Icon'
import { WaitingMark } from '@/features/friends/GameNews'
import { useWaitingCount } from '@/hooks/useFriends'
import { useAuth } from '@/contexts/AuthContext'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { t } from '@/i18n/es'
import { getConfig } from '@/lib/config'
import { cn } from '@/lib/utils'

/** The site header. A game screen has none: not on screen, nor for the Tab key. */
export function Navigation() {
  const { isAuthenticated } = useAuth()
  return (
    <header className="surface-table oak fixed inset-x-0 top-0 z-nav shadow-panel group-has-data-whole-window/page:hidden short:absolute">
      <nav
        aria-label={t.common.nav.label}
        className="@container mx-auto flex min-h-16 max-w-6xl flex-wrap items-center justify-between gap-x-2 px-3 sm:px-4 lg:px-6"
      >
        <Link
          to={isAuthenticated ? '/home' : '/'}
          className="focus-ring initials flex min-h-touch min-w-touch items-center truncate rounded-sm text-2xl"
        >
          {getConfig().appName}
        </Link>
        <div className="flex min-w-0 items-center gap-1 max-sm:shrink-0 sm:gap-2">
          {isAuthenticated ? <PlayerLinks /> : <VisitorLinks />}
        </div>
      </nav>
      <div aria-hidden className="h-1 border-y border-black/60 bg-gold" />
    </header>
  )
}

/** `aria-current` marks the page the player is on. */
const navLink = cn(buttonVariants({ variant: 'ghost' }), 'aria-[current=page]:bg-wash')

function PlayerLinks() {
  const { data: user } = useCurrentUser()
  const waiting = useWaitingCount()
  return (
    <>
      {/* With large text on a phone, the name of the app is the way home. */}
      <Link to="/home" className={cn(navLink, '@max-[16rem]:hidden')}>
        {t.common.nav.home}
      </Link>
      <Link
        to="/clasificacion"
        aria-label={t.ranking.title}
        className={cn(navLink, 'max-md:size-touch max-md:px-0')}
      >
        {/* A phone has room for the sign alone. */}
        <Icon name="ranking" className="md:hidden" />
        <span className="max-md:hidden">{t.ranking.title}</span>
      </Link>
      <Link
        to="/amigos"
        aria-label={t.friends.open(waiting)}
        className={cn(navLink, 'gap-2 max-md:size-touch max-md:px-0')}
      >
        <Icon name="friend" />
        <span className="max-md:hidden">{t.friends.title}</span>
        <WaitingMark />
      </Link>
      <Link
        to="/perfil"
        aria-label={user ? t.account.profile.open(user.display_name) : t.account.profile.title}
        className={cn(navLink, 'min-w-[52px] shrink gap-2 px-2')}
      >
        {user ? (
          <>
            <PlayerAvatar name={user.display_name} avatar={user.avatar} className="size-[36px]" />
            <span className="max-w-40 min-w-0 truncate max-sm:hidden">{user.display_name}</span>
          </>
        ) : (
          <Skeleton className="size-[36px]" />
        )}
      </Link>
    </>
  )
}

function VisitorLinks() {
  // On the way to an invitation, the other form must lead there too.
  const { redirect } = useSearch({ strict: false })
  return (
    <>
      <Link to="/login" search={{ redirect }} className={navLink}>
        {t.auth.signIn}
      </Link>
      {/* Small screens have no room for both; the login page links to it. */}
      <Link
        to="/register"
        search={{ redirect }}
        className={buttonVariants({ variant: 'outline', className: 'max-sm:hidden' })}
      >
        {t.auth.signUp}
      </Link>
    </>
  )
}
