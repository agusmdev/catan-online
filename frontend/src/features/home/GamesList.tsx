import { Link } from '@tanstack/react-router'
import { LoadError } from '@/components/LoadError'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Badge } from '@/components/ui/badge'
import { buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { Skeleton } from '@/components/ui/skeleton'
import { GameLinks } from '@/features/ranking/GameLinks'
import { useGames } from '@/hooks/useGames'
import { t } from '@/i18n/es'
import { LOADING_3D } from '@/lib/art3d'
import { cn } from '@/lib/utils'
import type { Game, GameSeat } from '@/types/game'

const text = t.home.games

/** The games to go back to. `GamesList` says why, when they cannot be read. */
export function OpenGames({ userId }: { userId: string }) {
  const { data } = useGames('open')
  return data ? <GamesSection title={text.open} games={data.items} userId={userId} /> : null
}

/** The last games that ended, and the state of the whole list: loading, failed or empty. */
export function GamesList({ userId }: { userId: string }) {
  const open = useGames('open')
  const recent = useGames('recent')
  const error = open.error ?? recent.error

  if (error) {
    const retry = () => void Promise.all([open.refetch(), recent.refetch()])
    return (
      <Card className="p-4 sm:p-6">
        <LoadError title={text.loadFailed} error={error} onRetry={retry} />
      </Card>
    )
  }
  if (!open.data || !recent.data) {
    return (
      <Card aria-busy className="space-y-3 p-4 sm:p-6">
        <p className="sr-only">{text.loading}</p>
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-14" />
        <Skeleton className="h-14" />
      </Card>
    )
  }
  if (open.data.items.length + recent.data.items.length === 0) {
    return (
      <Card>
        <EmptyState
          icon={<img src={LOADING_3D} alt="" className="art size-32" />}
          title={text.empty.title}
          description={text.empty.text}
        />
      </Card>
    )
  }
  return (
    <GamesSection title={text.recent} games={recent.data.items} userId={userId}>
      <Link
        to="/jugador/$userId"
        params={{ userId }}
        className={cn(buttonVariants({ variant: 'link' }), 'mb-2 px-0')}
      >
        {t.ranking.standing.history}
      </Link>
    </GamesSection>
  )
}

interface GamesSectionProps {
  title: string
  games: Game[]
  userId: string
  /** Under the games. */
  children?: React.ReactNode
}

function GamesSection({ title, games, userId, children }: GamesSectionProps) {
  if (games.length === 0) return null
  return (
    <Card className="p-4 pb-1 sm:p-6 sm:pb-3">
      <h2 className="text-2xl">{title}</h2>
      <ul className="mt-2 divide-y divide-line">
        {games.map(game => (
          <GameRow key={game.id} game={game} userId={userId} />
        ))}
      </ul>
      {children}
    </Card>
  )
}

function GameRow({ game, userId }: { game: Game; userId: string }) {
  const you = game.seats.find(({ player }) => player?.id === userId)
  const rivals = game.seats.filter(seat => seat !== you)
  const people = rivals.flatMap(({ player }) => player ?? [])
  const bots = rivals.filter(seat => !seat.player && seat.bot_level).length
  const names = [
    ...people.map(player => player.display_name),
    ...rivals.filter(seat => !seat.player && !seat.bot_level).map(() => text.deletedPlayer),
    ...(bots ? [text.bots(bots)] : []),
  ]
  const isOpen = game.status === 'running' || game.status === 'lobby'
  return (
    <li className="relative flex min-h-touch flex-wrap items-center gap-x-3 py-3">
      {people.length > 0 && (
        <div className="flex shrink-0 -space-x-4 max-sm:hidden">
          {people.map(player => (
            <PlayerAvatar key={player.id} name={player.display_name} avatar={player.avatar} />
          ))}
        </div>
      )}
      <div className="min-w-0 flex-1 basis-40">
        <p className="truncate font-bold">
          {isOpen ? (
            // The whole row opens the game, or the room where it waits. Both have the same id.
            <Link
              {...(game.status === 'running'
                ? { to: '/partida/$gameId', params: { gameId: game.id } }
                : { to: '/sala/$roomId', params: { roomId: game.id } })}
              className="underline decoration-1 underline-offset-4 outline-none after:absolute after:inset-0 after:rounded-md hover:after:bg-wash focus-visible:after:outline-3 focus-visible:after:outline-ring"
            >
              {text.with(names)}
            </Link>
          ) : (
            text.with(names)
          )}
        </p>
        <p className="text-sm text-muted-foreground">
          {[
            text.kind[game.kind],
            game.finished_at ? text.finished(game.finished_at) : text.created(game.created_at),
          ].join(' · ')}
        </p>
      </div>
      <GameState game={game} you={you} />
      {game.status === 'finished' && game.finished_at && (
        <GameLinks gameId={game.id} finishedAt={game.finished_at} className="basis-full" />
      )}
    </li>
  )
}

function GameState({ game, you }: { game: Game; you?: GameSeat }) {
  if (game.status === 'lobby') return <Badge>{text.lobby}</Badge>
  if (game.status === 'running') {
    return you && game.awaited_seats.includes(you.seat) ? (
      <Badge variant="active">{text.yourTurn}</Badge>
    ) : (
      <Badge>{text.waiting}</Badge>
    )
  }
  // First: a game that stopped after they left has no outcome.
  if (you?.left) return <Badge variant="danger">{text.abandoned}</Badge>
  if (game.status === 'aborted') return <Badge>{text.aborted}</Badge>
  const won = you?.seat === game.winner_seat
  return (
    <div className="flex flex-col items-end gap-1">
      {won ? (
        <Badge variant="gold">{text.won}</Badge>
      ) : (
        you?.place != null && <Badge>{text.place(you.place)}</Badge>
      )}
      {you?.points != null && (
        <span className="text-sm text-muted-foreground">{text.points(you.points)}</span>
      )}
    </div>
  )
}
