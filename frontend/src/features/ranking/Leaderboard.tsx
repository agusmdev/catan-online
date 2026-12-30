import { useRef } from 'react'
import { Link } from '@tanstack/react-router'
import { PaintedIcon } from '@/components/PaintedPicture'
import { LoadError } from '@/components/LoadError'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Badge } from '@/components/ui/badge'
import { Card } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { Skeleton } from '@/components/ui/skeleton'
import { LoadMore } from '@/features/ranking/LoadMore'
import { PlaceMark } from '@/features/ranking/PlaceMark'
import { useLeaderboard, useStanding } from '@/hooks/useRanking'
import { t } from '@/i18n/es'
import { number } from '@/i18n/format'
import { cn } from '@/lib/utils'
import type { LeaderboardEntry } from '@/types/ranking'

const text = t.ranking

/** The ranked players, best first. The reader's own line is always there, also before its page is. */
export function Leaderboard({ userId }: { userId: string }) {
  const list = useRef<HTMLOListElement>(null)
  const query = useLeaderboard()
  const own = useStanding(userId).data?.entry
  const entries = query.data

  if (!entries) {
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
            {Array.from({ length: 6 }, (_, row) => (
              <Skeleton key={row} className="h-14" />
            ))}
          </div>
        )}
      </Card>
    )
  }
  if (entries.length === 0) {
    return (
      <Card ornament>
        <EmptyState
          icon={<PaintedIcon name="trophy" className="size-16" />}
          title={text.empty.title}
          description={text.empty.text}
        />
      </Card>
    )
  }
  const isFar = own && !entries.some(({ player }) => player.id === userId)
  return (
    <Card ornament>
      <ol ref={list} aria-label={text.title} className="divide-y divide-line px-2 py-1 sm:px-4">
        {entries.map(entry => (
          <Row key={entry.player.id} entry={entry} isYou={entry.player.id === userId} />
        ))}
        {isFar && <Row entry={own} isYou isFar />}
      </ol>
      <div className="px-4 pb-4 empty:hidden sm:px-6 sm:pb-6">
        <LoadMore
          list={list}
          count={entries.length}
          query={query}
          label={text.more}
          failed={text.moreFailed}
        />
      </div>
    </Card>
  )
}

function Row({
  entry,
  isYou,
  isFar = false,
}: {
  entry: LeaderboardEntry
  isYou: boolean
  /** There are places between the line above and this one. */
  isFar?: boolean
}) {
  const { place, player, rating, games_played, wins } = entry
  const isTop = place <= 3
  return (
    <li
      className={cn(
        'relative flex flex-wrap items-center gap-2 px-1 py-2.5 sm:gap-4 sm:px-2',
        isYou && 'bg-sunken',
        isFar && 'mt-3 border-t-2 border-dashed border-line-strong'
      )}
    >
      <PlaceMark place={place} />
      <PlayerAvatar
        name={player.display_name}
        avatar={player.avatar}
        className={cn('max-sm:size-10', isTop && 'sm:size-14')}
      />
      {/* With large text the name takes its own line, under the picture. */}
      <div className="flex min-w-0 flex-1 basis-40 flex-wrap items-center gap-x-3">
        <div className="min-w-0 flex-1 basis-24">
          <p className="flex flex-wrap items-center gap-x-2">
            {/* The whole row opens the player's page. */}
            <Link
              to="/jugador/$userId"
              params={{ userId: player.id }}
              data-entry={isFar ? undefined : true}
              className={cn(
                'min-w-0 font-bold break-words decoration-1 underline-offset-4 outline-none after:absolute after:inset-0 after:rounded-md hover:underline hover:after:bg-wash focus-visible:after:outline-3 focus-visible:after:-outline-offset-3 focus-visible:after:outline-ring',
                isTop && 'text-lg'
              )}
            >
              {player.display_name}
            </Link>
            {isYou && <Badge>{text.you}</Badge>}
          </p>
          <p className="text-sm text-muted-foreground">{text.record(games_played, wins)}</p>
        </div>
        <p className="font-display text-2xl text-gold-ink">
          <span className="sr-only">{text.rating} </span>
          {number(rating)}
        </p>
      </div>
    </li>
  )
}
