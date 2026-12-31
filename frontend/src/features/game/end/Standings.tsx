import { GameIcon } from '@/components/GameIcon'
import { Icon } from '@/components/Icon'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Badge } from '@/components/ui/badge'
import { RULES } from '@/features/expansions/murallas/rules'
import { PersonDialog } from '@/features/moderation/PersonDialog'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type { GameStatistics, SeatStatistics } from '@/types/finished-game'
import type { EndPlayer } from './players'

const text = t.end.standings
/** The points of one of each in Murallas. */
const WORTH = {
  laurels: RULES.laurelPoints,
  landmarks: RULES.landmarkPoints,
  thriving: RULES.thrivingPoints,
}

interface Tile {
  source: string
  icon: React.ReactNode
  count: number
  /** The points of one. */
  each: number
  fill: string
}

/** One row for each thing that gave points, in the order of the sentence below them. */
function tilesOf({ points, murallas }: SeatStatistics): Tile[] {
  const ruins = murallas?.ruins ?? 0
  const gold = 'bg-gold text-ink'
  const forest = 'bg-forest text-on-forest'
  return [
    {
      source: 'settlements',
      icon: <GameIcon name="settlement" />,
      count: points.settlements,
      each: 1,
      fill: 'bg-desert text-ink',
    },
    {
      source: 'cities',
      icon: <GameIcon name="city" />,
      count: (points.cities - ruins) / 2,
      each: 2,
      fill: 'bg-mountains text-ink',
    },
    {
      source: 'ruins',
      icon: <Icon name="murallas/ruin" />,
      count: ruins,
      each: 1,
      fill: 'bg-mountains text-ink',
    },
    {
      source: 'longest_road',
      icon: <GameIcon name="road" />,
      count: points.longest_road / 2,
      each: 2,
      fill: gold,
    },
    {
      source: 'largest_army',
      icon: <GameIcon name="knight" />,
      count: points.largest_army / 2,
      each: 2,
      fill: gold,
    },
    {
      source: 'victory_point_cards',
      icon: <GameIcon name="development" />,
      count: points.victory_point_cards,
      each: 1,
      fill: 'bg-pasture text-ink',
    },
    ...(murallas
      ? [
          {
            source: 'laurels',
            icon: <Icon name="murallas/laurel" />,
            count: murallas.laurels,
            each: WORTH.laurels,
            fill: forest,
          },
          {
            source: 'landmarks',
            icon: <Icon name="murallas/works" />,
            count: murallas.landmarks,
            each: WORTH.landmarks,
            fill: forest,
          },
          {
            source: 'thriving',
            icon: <Icon name="murallas/improve" />,
            count: murallas.thriving,
            each: WORTH.thriving,
            fill: forest,
          },
        ]
      : [
          {
            source: 'expansion',
            icon: <GameIcon name="expansion" />,
            count: points.expansion,
            each: 1,
            fill: forest,
          },
        ]),
  ]
}

/** The points as tiles in a row: a tile is as long as the points it gives. */
function PointTiles({ seat }: { seat: SeatStatistics }) {
  return (
    <div aria-hidden className="art flex flex-wrap gap-0.5">
      {tilesOf(seat).flatMap(({ source, icon, count, each, fill }) =>
        Array.from({ length: count }, (_, index) => (
          <span
            key={`${source}-${index}`}
            data-points={each}
            className={cn(
              'grid h-[24px] place-items-center rounded-xs border border-quill *:size-[16px]',
              fill
            )}
            // With the gap between two of them, so that all rows can be compared.
            style={{ width: each * 24 - 2 }}
          >
            {icon}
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
          const { points, murallas } = seats[seat]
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
                <PointTiles seat={seats[seat]} />
                <p className="text-sm text-muted-foreground">
                  {text.sources(points, murallas && { ...murallas, worth: WORTH })}
                </p>
              </div>
            </li>
          )
        })}
    </ol>
  )
}
