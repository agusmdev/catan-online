import { Link } from '@tanstack/react-router'
import { Page } from '@/components/Page'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { SiteFooter } from '@/components/SiteFooter'
import { ThemeSwitch } from '@/components/ThemeSwitch'
import { buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { ConfirmEmail } from '@/features/account/ConfirmEmail'
import { ProfileForm } from '@/features/account/ProfileForm'
import { ViewSetting } from '@/features/board3d/ViewSetting'
import { SoundSettings } from '@/features/game/sound/SoundSettings'
import { GamesList, OpenGames } from '@/features/home/GamesList'
import { JustLeft } from '@/features/moderation/JustLeft'
import { StartRanked } from '@/features/queue/StartRanked'
import { PublicRooms } from '@/features/room/PublicRooms'
import { StartRoom } from '@/features/room/StartRoom'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type { User } from '@/types/user'

interface HomePageProps {
  user: User
  /** A guest that one click created, who has not chosen a name yet. */
  isNew?: boolean
  onWelcomed: () => void
}

/** In the open door of the hall: the table is laid, and your games wait on it. */
export function HomePage({ user, isNew, onWelcomed }: HomePageProps) {
  return (
    <Page
      scene="door"
      crop="object-[62%_60%]"
      mark={
        <PlayerAvatar
          name={user.display_name}
          avatar={user.avatar}
          large
          className="size-14 md:size-20"
        />
      }
      title={t.home.greeting(user.display_name)}
    >
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1fr)_20rem] lg:items-start lg:gap-6">
        <div className="space-y-4 lg:space-y-6">
          {isNew && (
            <Card className="p-4 sm:p-6">
              <h2 className="text-2xl">{t.home.welcome.title}</h2>
              <p className="mt-1 mb-4 text-muted-foreground">{t.home.welcome.text}</p>
              <ProfileForm key={user.id} user={user} primary onSaved={onWelcomed} />
            </Card>
          )}
          <JustLeft />
          <StartRoom primary={!isNew} />
          <p className="flex flex-wrap items-center gap-x-2">
            {t.tutorial.firstTime}
            <Link to="/aprender" className={cn(buttonVariants({ variant: 'link' }), 'px-0')}>
              {t.tutorial.enter}
            </Link>
          </p>
          <OpenGames userId={user.id} />
          <PublicRooms />
          <GamesList userId={user.id} />
        </div>
        <aside className="space-y-6 max-lg:mt-2">
          <StartRanked />
          {user.is_guest && (
            <section>
              <h2 className="text-2xl">{t.account.guest.title}</h2>
              <p className="mt-1 text-muted-foreground">{t.account.guest.text}</p>
              <Link
                to="/register"
                className={buttonVariants({
                  variant: 'secondary',
                  className: 'mt-4 w-full sm:w-auto lg:w-full',
                })}
              >
                {t.account.guest.upgrade}
              </Link>
            </section>
          )}
          <ConfirmEmail user={user} level="h2" />
          <Card className="p-4 sm:p-5">
            <h2 className="mb-3 text-2xl">{t.home.settings}</h2>
            <ThemeSwitch />
            <h3 className="mt-5 mb-2 text-lg font-bold">{t.board.view.label}</h3>
            <ViewSetting />
            <h3 className="mt-5 mb-2 text-lg font-bold">{t.sound.title}</h3>
            <SoundSettings />
          </Card>
          <SiteFooter />
        </aside>
      </div>
    </Page>
  )
}
