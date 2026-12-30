import { useEffect, useRef } from 'react'
import { Link, useNavigate } from '@tanstack/react-router'
import { PaintedIcon } from '@/components/PaintedPicture'
import { LoadError } from '@/components/LoadError'
import { ConnectNow } from '@/components/ConnectNow'
import { Page as PageFrame } from '@/components/Page'
import { Button, buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { t } from '@/i18n/es'
import type { PaintedIcon as IconName } from '@/lib/art3d'
import { tryAgain } from '@/lib/socket/hooks'
import type { Uuid } from '@/lib/socket/messages'
import type { User } from '@/types/user'
import { clock, useSecondsLeft } from './clock'
import { useSearch, type Search } from './useSearch'
import { Waiting } from './Waiting'

const text = t.matchmaking

/** /clasificatoria: what a ranked game means, the search, and the way into the game. */
export function QueueScreen() {
  const { data: user, error, retry } = useCurrentUser()
  if (user) return user.is_guest ? <NeedsAccount /> : <Queue user={user} />
  return (
    <Page title={text.title}>
      {error ? (
        <LoadError title={t.account.loadFailed} error={error} onRetry={() => void retry()} />
      ) : (
        <Loading />
      )}
    </Page>
  )
}

function Queue({ user }: { user: User }) {
  const search = useSearch()
  const { connection } = search

  if (connection === 'replaced' || connection === 'stopped' || connection === 'outdated') {
    const why = connection === 'replaced' ? text.replaced : t.connection[connection]
    return (
      <Page title={why.title}>
        <p role="alert">{why.description}</p>
        <Ways>
          <Button onClick={tryAgain}>{why.action}</Button>
          <Home />
        </Ways>
      </Page>
    )
  }
  switch (search.at) {
    case 'loading':
      return (
        <Page title={text.title}>
          <Loading />
        </Page>
      )
    case 'found':
      return <Found gameId={search.gameId} />
    case 'playing':
      return (
        <Page title={text.playing.title}>
          <p>{text.playing.text}</p>
          <Ways>
            <Link
              to="/partida/$gameId"
              params={{ gameId: search.gameId }}
              className={buttonVariants()}
            >
              {text.playing.action}
            </Link>
            <Home />
          </Ways>
        </Page>
      )
    case 'waiting':
      return (
        <Page title={text.waiting.title}>
          <Waiting user={user} search={search} />
        </Page>
      )
    case 'ready':
      return (
        <Page title={text.title}>
          <Ready search={search} />
        </Page>
      )
  }
}

const RULES: [IconName, { title: string; text: string }][] = [
  ['ranking', text.rules.rating],
  ['timer', text.rules.table],
  ['door-open', text.rules.leaving],
]

function Ready({ search }: { search: Search & { at: 'ready' } }) {
  const { connection, ended, roomId, waitUntil } = search
  const secondsLeft = useSecondsLeft(waitUntil)
  const isOnline = connection === 'online'
  return (
    <>
      {ended && (
        <p role="status" className="mb-4 font-bold">
          {text.ended[ended]}
        </p>
      )}
      {waitUntil !== null && (
        <div className="mb-5 border-b border-line pb-4">
          <div role="status">
            <p className="font-bold">{secondsLeft > 0 ? text.wait.title : text.wait.over}</p>
            {secondsLeft > 0 && <p className="mt-1 text-muted-foreground">{text.wait.text}</p>}
          </div>
          {/* Outside of the status, so that no screen reader says each second. */}
          {secondsLeft > 0 && (
            <p
              role="timer"
              aria-label={text.wait.timer}
              className="mt-2 font-display text-4xl tabular-nums"
            >
              {clock(secondsLeft)}
            </p>
          )}
        </div>
      )}
      <h2 className="text-xl">{text.rules.title}</h2>
      <ul className="mt-3 space-y-4 short:space-y-2">
        {RULES.map(([icon, rule]) => (
          <li key={icon} className="flex gap-3">
            <PaintedIcon name={icon} className="size-10" />
            <div className="min-w-0">
              <p className="font-bold">{rule.title}</p>
              <p className="text-muted-foreground">{rule.text}</p>
            </div>
          </li>
        ))}
      </ul>
      {roomId && (
        <p className="mt-4 border-t border-line pt-3">
          {text.room.text}{' '}
          <Link
            to="/sala/$roomId"
            params={{ roomId }}
            className={buttonVariants({ variant: 'link', className: 'px-1' })}
          >
            {text.room.open}
          </Link>
        </p>
      )}
      <div className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-2 short:mt-3">
        <Button
          size="lg"
          className="max-sm:w-full"
          disabled={!isOnline || secondsLeft > 0}
          loading={search.isBusy}
          onClick={search.search}
        >
          {text.search}
        </Button>
        {(connection === 'reconnecting' || connection === 'restarting') && (
          <>
            <p role="status" className="min-w-0 basis-60 grow text-link">
              {t.connection.note[connection]} {text.offline}
            </p>
            <ConnectNow />
          </>
        )}
      </div>
    </>
  )
}

function Found({ gameId }: { gameId: Uuid }) {
  const navigate = useNavigate()
  useEffect(() => {
    // `replace`: "back" from the game must not land in a search that is over.
    void navigate({ to: '/partida/$gameId', params: { gameId }, replace: true })
  }, [gameId, navigate])
  return (
    <p role="status" className="px-4 pt-40 text-center font-display text-2xl">
      {text.found}
    </p>
  )
}

/** A ranked game needs an account. The guest's name and games stay, and they come back here. */
function NeedsAccount() {
  return (
    <Page title={text.guest.title}>
      <p>{text.guest.text}</p>
      <Ways>
        <Link to="/register" search={{ redirect: '/clasificatoria' }} className={buttonVariants()}>
          {text.guest.action}
        </Link>
        <Home />
      </Ways>
    </Page>
  )
}

const Ways = ({ children }: { children: React.ReactNode }) => (
  <div className="mt-5 flex flex-wrap gap-2">{children}</div>
)

const Home = () => (
  <Link to="/home" className={buttonVariants({ variant: 'ghost' })}>
    {text.home}
  </Link>
)

function Page({ title, children }: { title: string; children: React.ReactNode }) {
  const heading = useRef<HTMLHeadingElement>(null)
  const shown = useRef(title)
  useEffect(() => {
    if (shown.current === title) return
    shown.current = title
    // The button that led here is gone: the keyboard goes on from the top of what replaced it.
    if (document.activeElement === document.body) heading.current?.focus()
  }, [title])
  return (
    <PageFrame scene="hearth" width="read" title={title} titleRef={heading}>
      <Card className="p-4 sm:p-6 short:py-4">{children}</Card>
    </PageFrame>
  )
}

function Loading() {
  return (
    <div aria-busy className="space-y-3">
      <p className="sr-only">{text.loading}</p>
      <Skeleton className="h-8 w-48" />
      <Skeleton className="h-14" />
      <Skeleton className="h-14" />
    </div>
  )
}
