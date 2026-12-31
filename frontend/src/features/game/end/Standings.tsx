import { GameIcon, type GameIconName } from '@/components/GameIcon'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Badge } from '@/components/ui/badge'
import { PersonDialog } from '@/features/moderation/PersonDialog'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type { GameStatistics, PointSources } from '@/types/finished-game'
import type { EndPlayer } from './players'

const text = t.end.standings

type Source = Exclude<keyof PointSources, 'total'>

const SOURCES: { source: Source; icon: GameIconName; each: number; fill: string }[] = [
  { source: 'settlements', icon: 'settlement', each: 1, fill: 'bg-desert text-ink' },
  { source: 'cities', icon: 'city', each: 2, fill: 'bg-mountains text-ink' },
  { source: 'longest_road', icon: 'road', each: 2, fill: 'bg-gold text-ink' },
  { source: 'largest_army', icon: 'knight', each: 2, fill: 'bg-gold text-ink' },
  { source: 'victory_point_cards', icon: 'development', each: 1, fill: 'bg-pasture text-ink' },
  { source: 'expansion', icon: 'expansion', each: 1, fill: 'bg-forest text-on-forest' },
]

/** The points as tiles in a row: a tile is as long as the points it gives. */
function PointTiles({ points }: { points: PointSources }) {
  return (
    <div aria-hidden className="art flex flex-wrap gap-0.5">
      {SOURCES.flatMap(({ source, icon, each, fill }) =>
        Array.from({ length: points[source] / each }, (_, index) => (
          <span
            key={`${source}-${index}`}
            className={cn(
              'grid h-[24px] place-items-center rounded-xs border border-quill',
              each === 2 ? 'w-[46px]' : 'w-[22px]',
              fill
            )}
          >
            <GameIcon name={icon} className="size-[16px]" />
          </span>
        ))
      )}
    </div>
  )
}

/** Everybody by place, with where each point came from. */
export function Standings({
  statistics: { game, seats },
  players,
}: {
  statistics: GameStatistics
  players: EndPlayer[]
}) {
  const placeOf = (seat: number) => game.seats[seat].place ?? players.length
  const hasPlayed = players.some(({ me }) => me)
  return (
    <ol className="divide-y divide-line">
      {[...players]
        .sort((a, b) => placeOf(a.seat) - placeOf(b.seat))
        .map(({ seat, name, colour, avatar, me }) => {
          const { points } = seats[seat]
          const { outcome, player } = game.seats[seat]
          return (
            <li key={seat} className="flex flex-wrap items-start gap-x-2 gap-y-2 py-4 sm:gap-x-4">
              <PlayerAvatar name={name} avatar={avatar} colour={colour} />
              <div className="min-w-0 flex-1 basis-24">
                <p className="text-lg font-bold wrap-anywhere">
                  {me ? t.end.summary.you(name) : name}
                </p>
                <p className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
                  {seat === game.winner_seat ? (
                    <Badge variant="gold">{t.status.player.winner}</Badge>
                  ) : (
                    text.place(placeOf(seat))
                  )}
                  {outcome === 'abandoned' && text.abandoned}
                  {outcome === 'replaced_by_bot' && text.replaced}
                </p>
              </div>
              <p className="font-display text-3xl text-gold-ink">
                <span aria-hidden>{points.total}</span>
                <span className="sr-only">{text.points(points.total)}</span>
              </p>
              {player && (
                <PersonDialog
                  person={{ id: player.id, name: player.display_name }}
                  gameId={hasPlayed ? game.id : undefined}
                />
              )}
              <div className="basis-full space-y-1.5">
                <PointTiles points={points} />
                <p className="text-sm text-muted-foreground">{text.sources(points)}</p>
              </div>
            </li>
          )
        })}
    </ol>
  )
}
