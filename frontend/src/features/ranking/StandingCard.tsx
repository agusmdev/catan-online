import { LoadError } from '@/components/LoadError'
import { Card } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Skeleton } from '@/components/ui/skeleton'
import { PlaceMark } from '@/features/ranking/PlaceMark'
import { RatingDelta } from '@/features/ranking/RatingDelta'
import { useStanding, type Standing } from '@/hooks/useRanking'
import { t } from '@/i18n/es'
import { number } from '@/i18n/format'

const text = t.ranking.standing

interface StandingCardProps {
  userId: string
  isYou: boolean
  /** A way on, under the numbers. */
  children?: React.ReactNode
}

/** The rating of a person, their place, and what the last ranked game did. */
export function StandingCard({ userId, isYou, children }: StandingCardProps) {
  const { data, error, refetch } = useStanding(userId)
  return (
    <Card className="p-4 sm:p-6" aria-busy={!data && !error}>
      {data ? (
        <>
          <h2 className="text-xl">{isYou ? text.yours : text.theirs}</h2>
          <Numbers standing={data} isYou={isYou} />
        </>
      ) : error ? (
        <LoadError title={text.loadFailed} error={error} onRetry={() => void refetch()} />
      ) : (
        <>
          <p className="sr-only">{text.loading}</p>
          <Skeleton className="h-7 w-32" />
          <Skeleton className="mt-3 h-12" />
        </>
      )}
      {children && <div className="mt-4">{children}</div>}
    </Card>
  )
}

function Numbers({ standing, isYou }: { standing: Standing; isYou: boolean }) {
  const { rating, entry, lastChange, games_played, games_needed } = standing
  if (rating === null) {
    return (
      <>
        <p className="mt-2 font-display text-2xl">{text.none}</p>
        <p className="mt-1 text-muted-foreground">{isYou ? text.yoursNone : text.theirsNone}</p>
      </>
    )
  }
  return (
    <>
      <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-2">
        <p className="font-display text-4xl">{number(rating)}</p>
        {lastChange && (
          <p className="min-w-0 flex-1 basis-28 text-sm text-muted-foreground">
            <RatingDelta change={lastChange} className="text-lg" />
            <span className="block">{text.lastChange}</span>
          </p>
        )}
      </div>
      {entry ? (
        <div className="mt-3 flex flex-wrap items-center gap-3 border-t border-line pt-3">
          <PlaceMark place={entry.place} />
          <p className="min-w-0 flex-1 basis-32">
            <span aria-hidden className="block font-bold">
              {t.ranking.place(entry.place)}
            </span>
            <span className="block text-sm text-muted-foreground">
              {t.ranking.record(entry.games_played, entry.wins)}
            </span>
          </p>
        </div>
      ) : (
        <div className="mt-3 border-t border-line pt-3">
          <p className="text-muted-foreground">
            {isYou ? text.needed(games_needed) : text.theirsNeeded}
          </p>
          {isYou && (
            <Progress
              className="mt-2"
              label={text.progress}
              value={games_played}
              max={games_played + games_needed}
            />
          )}
        </div>
      )}
    </>
  )
}
