import type { ReactNode } from 'react'
import { Link } from '@tanstack/react-router'
import { PlayIcon } from 'lucide-react'
import { Page } from '@/components/Page'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useGameStatistics } from '@/hooks/useFinishedGame'
import { t } from '@/i18n/es'
import { number } from '@/i18n/format'
import type { GameStatistics } from '@/types/finished-game'
import { MovedCards, ReceivedCards, WallsTable } from './CardTables'
import { DiceChart } from './DiceChart'
import { EndProblem } from './EndProblem'
import { endPlayers } from './players'
import { PointsChart } from './PointsChart'
import { Standings } from './Standings'

const text = t.end.summary
/** The island and what lies around it, not the chairs. */
const CROP = 'object-[50%_82%]'

/** /partida/$gameId/resumen: a finished game in numbers. */
export function SummaryPage({ gameId }: { gameId: string }) {
  const { data, error, refetch } = useGameStatistics(gameId)
  const { data: user } = useCurrentUser()
  if (data) return <Summary statistics={data} userId={user?.id} />
  return (
    <Page scene="table-wide" crop={CROP} title={text.title} aria-busy={!error}>
      {error ? (
        <div className="max-w-2xl">
          <EndProblem error={error} onRetry={() => void refetch()} />
        </div>
      ) : (
        <>
          <p className="sr-only">{text.loading}</p>
          <div className="grid gap-4 lg:grid-cols-2 lg:gap-6">
            <Skeleton className="h-96" />
            <Skeleton className="h-96" />
          </div>
        </>
      )}
    </Page>
  )
}

function Panel({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  return (
    <Card className="p-4 sm:p-6">
      <div className="mb-3 flex flex-wrap items-baseline justify-between gap-x-4">
        <h2 className="text-2xl">{title}</h2>
        {note && <p className="text-sm text-muted-foreground">{note}</p>}
      </div>
      {children}
    </Card>
  )
}

function Summary({ statistics, userId }: { statistics: GameStatistics; userId?: string }) {
  const { game, seats, dice } = statistics
  const players = endPlayers(game, userId)
  const winner = players[game.winner_seat]
  const facts = [
    [text.duration, text.length(statistics.duration_seconds)],
    [text.turns, number(statistics.turns)],
    [text.moves, number(statistics.moves)],
  ]
  return (
    <Page
      scene="table-wide"
      crop={CROP}
      mark={
        <PlayerAvatar
          name={winner.name}
          avatar={winner.avatar}
          colour={winner.colour}
          large
          className="size-16 md:size-20"
        />
      }
      title={winner.me ? text.youWon : text.won(winner.name)}
      lead={[text.kind[game.kind], text.finished(game.finished_at)].join(' · ')}
    >
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-4">
        <dl aria-label={text.facts} className="flex flex-wrap gap-x-8 gap-y-2">
          {facts.map(([label, value]) => (
            <div key={label} className="flex flex-col">
              <dt className="text-sm text-muted-foreground">{label}</dt>
              <dd className="font-display text-2xl">{value}</dd>
            </div>
          ))}
        </dl>
        <Link
          to="/partida/$gameId/repeticion"
          params={{ gameId: game.id }}
          className={buttonVariants({ size: 'lg', className: 'max-sm:w-full' })}
        >
          <PlayIcon aria-hidden />
          {text.replay}
        </Link>
      </div>
      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2 lg:items-start lg:gap-6">
        <div className="grid min-w-0 grid-cols-1 gap-4 lg:gap-6">
          <Panel title={t.end.standings.title}>
            <Standings statistics={statistics} players={players} />
          </Panel>
          {seats.some(({ murallas }) => murallas) && (
            <Panel title={t.end.walls.title}>
              <WallsTable seats={seats} players={players} />
            </Panel>
          )}
          <Panel title={t.end.received.title} note={t.end.received.hint}>
            <ReceivedCards seats={seats} players={players} />
          </Panel>
        </div>
        <div className="grid min-w-0 grid-cols-1 gap-4 lg:gap-6">
          <Panel title={t.end.progress.title}>
            <PointsChart statistics={statistics} players={players} />
          </Panel>
          <Panel
            title={t.end.dice.title}
            note={t.end.dice.rolls(dice.reduce((sum, { count }) => sum + count, 0))}
          >
            <DiceChart dice={dice} />
          </Panel>
          <Panel title={t.end.moved.title}>
            <MovedCards seats={seats} players={players} />
          </Panel>
        </div>
      </div>
    </Page>
  )
}
