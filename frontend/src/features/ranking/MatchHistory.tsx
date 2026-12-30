import { useRef } from 'react'
import { Crest } from '@/components/Crest'
import { Icon } from '@/components/Icon'
import { PaintedIcon } from '@/components/PaintedPicture'
import { LoadError } from '@/components/LoadError'
import { Badge } from '@/components/ui/badge'
import { Card } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { Skeleton } from '@/components/ui/skeleton'
import { GameLinks } from '@/features/ranking/GameLinks'
import { LoadMore } from '@/features/ranking/LoadMore'
import { RatingDelta } from '@/features/ranking/RatingDelta'
import type { useMatches } from '@/hooks/useRanking'
import { t } from '@/i18n/es'
import { day, number } from '@/i18n/format'
import type { GameSeat } from '@/types/game'
import type { Match } from '@/types/ranking'

const text = t.ranking.matches

interface MatchHistoryProps {
  query: ReturnType<typeof useMatches>
  isYou: boolean
}

/** The finished games of a person, as a chronicle: by month, with the day in the margin. */
export function MatchHistory({ query, isYou }: MatchHistoryProps) {
  const list = useRef<HTMLDivElement>(null)
  const matches = query.data

  if (!matches) {
    return (
      <Card className="p-4 sm:p-6" aria-busy={!query.error}>
        {query.error ? (
          <LoadError
            title={text.loadFailed}
            error={query.error}
            onRetry={() => void query.refetch()}
          />
        ) : (
          <div className="space-y-3">
            <p className="sr-only">{text.loading}</p>
            <Skeleton className="h-8 w-48" />
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
          </div>
        )}
      </Card>
    )
  }
  if (matches.length === 0) {
    return (
      <Card ornament>
        <EmptyState
          icon={<PaintedIcon name="dice" className="size-16" />}
          title={text.empty.title}
          description={isYou ? text.empty.yours : text.empty.theirs}
        />
      </Card>
    )
  }
  const months = byMonth(matches)
  return (
    <Card ornament>
      <div ref={list} className="px-4 pt-4 sm:px-6">
        {months.map(([month, games]) => (
          <section key={month} className="mb-4">
            <h2 className="text-2xl">{month}</h2>
            <ul className="divide-y divide-line">
              {games.map(match => (
                <MatchRow key={match.game.id} match={match} isYou={isYou} />
              ))}
            </ul>
          </section>
        ))}
      </div>
      <div className="px-4 pb-4 empty:hidden sm:px-6 sm:pb-6">
        <LoadMore
          list={list}
          count={matches.length}
          query={query}
          label={text.more}
          failed={text.moreFailed}
        />
      </div>
    </Card>
  )
}

function byMonth(matches: Match[]): [string, Match[]][] {
  const months = new Map<string, Match[]>()
  for (const match of matches) {
    const name = text.month(match.game.finished_at)
    months.set(name, [...(months.get(name) ?? []), match])
  }
  return [...months]
}

function MatchRow({ match, isYou }: { match: Match; isYou: boolean }) {
  const { game, seat, rating_change } = match
  const person = game.seats.find(other => other.seat === seat)
  const table = [...game.seats].sort((one, other) => (one.place ?? 9) - (other.place ?? 9))
  return (
    <li
      data-entry
      tabIndex={-1}
      className="focus-ring flex flex-wrap gap-x-4 gap-y-1 rounded-sm py-4 -outline-offset-3!"
    >
      <time dateTime={game.finished_at} className="min-w-9 shrink-0">
        <span className="sr-only">{day(game.finished_at)}</span>
        <span aria-hidden className="font-display text-3xl text-gold-ink">
          {new Date(game.finished_at).getDate()}
        </span>
      </time>
      <div className="min-w-0 flex-1 basis-48">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          {person && <Result seat={person} isYou={isYou} />}
          <span className="text-sm text-muted-foreground">{text.kind[game.kind]}</span>
          {rating_change && (
            <span className="ml-auto inline-flex items-center gap-2">
              <RatingDelta change={rating_change} />
              <span className="text-sm text-muted-foreground">
                <span className="sr-only">{t.ranking.rating} </span>
                {number(rating_change.after)}
              </span>
            </span>
          )}
        </div>
        <ul
          aria-label={text.players}
          className="mt-2 grid grid-cols-[repeat(auto-fit,minmax(min(100%,13rem),1fr))] gap-x-6 gap-y-1"
        >
          {table.map(other => (
            <SeatLine key={other.seat} seat={other} isPerson={other === person} />
          ))}
        </ul>
        <GameLinks gameId={game.id} finishedAt={game.finished_at} className="mt-1" />
      </div>
    </li>
  )
}

/** First place with another outcome is no victory: a bot played on for them. */
function Result({ seat, isYou }: { seat: GameSeat; isYou: boolean }) {
  const whose = isYou ? 'yours' : 'theirs'
  if (seat.outcome === 'abandoned') return <Badge variant="danger">{text.abandoned[whose]}</Badge>
  if (seat.outcome === 'replaced_by_bot') return <Badge variant="danger">{text.replaced}</Badge>
  if (seat.place === 1) return <Badge variant="gold">{text.won[whose]}</Badge>
  return seat.place === null ? null : <Badge>{text.place(seat.place)}</Badge>
}

function SeatLine({ seat, isPerson }: { seat: GameSeat; isPerson: boolean }) {
  const name = seat.player?.display_name ?? (seat.bot_level ? text.bot : text.deletedPlayer)
  return (
    <li className="flex items-center gap-2 text-sm">
      {seat.colour && <Crest seal colour={seat.colour} className="h-6" />}
      {/* With large text the points go under the name. */}
      <span className="flex min-w-0 flex-1 flex-wrap items-center justify-between gap-x-2">
        <span className="flex min-w-0 flex-1 basis-28 items-center gap-2">
          <span className={isPerson ? 'min-w-0 font-bold break-words' : 'min-w-0 break-words'}>
            {name}
          </span>
          {seat.place === 1 && (
            <>
              <Icon name="trophy" className="size-4 text-gold-ink" />
              <span className="sr-only">{text.winner}</span>
            </>
          )}
        </span>
        {seat.points !== null && (
          <span className="shrink-0 text-muted-foreground">{text.points(seat.points)}</span>
        )}
      </span>
    </li>
  )
}
