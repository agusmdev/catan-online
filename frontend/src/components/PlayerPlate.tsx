import type { Colour } from '@/lib/engine/contract'
import { Crest, PlayerBand, RoadPattern } from '@/components/Crest'
import { GameIcon, type GameIconName } from '@/components/GameIcon'
import { Icon } from '@/components/Icon'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'

export interface PlatePlayer {
  name: string
  colour: Colour
  points: number
  /** Cards in hand. Everybody may see how many. */
  cards: number
  /** Not in a game without them. */
  developments?: number
  knights: number
  road: number
}

interface PlayerPlateProps {
  player: PlatePlayer
  /** It is this player's turn: the plate becomes vellum and says so. */
  active?: boolean
  offline?: boolean
  /** More about the seat, in place of "Juega" and "Sin conexión". */
  status?: React.ReactNode
  /** The narrow form, for the row of rivals on a phone. */
  compact?: boolean
  className?: string
}

function Stat({ icon, value, label }: { icon: GameIconName; value: number; label: string }) {
  return (
    <span role="img" aria-label={label} className="inline-flex items-center gap-1 text-sm">
      <GameIcon name={icon} className="size-4.5 text-muted-foreground" />
      {value}
    </span>
  )
}

/** One player during the game. */
export function PlayerPlate({
  player,
  active = false,
  offline = false,
  status: ownStatus,
  compact = false,
  className,
}: PlayerPlateProps) {
  const { parts } = t.design
  const statusText = offline ? parts.offline : active ? parts.playing : null
  const status =
    ownStatus !== undefined
      ? ownStatus
      : statusText && (
          <span
            className={cn(
              'inline-flex min-w-0 items-center gap-1 text-sm font-bold',
              offline ? 'text-muted-foreground' : 'text-link'
            )}
          >
            {offline && <Icon name="connection-lost" className="size-4" />}
            {statusText}
          </span>
        )
  const points = (
    <span
      role="img"
      aria-label={parts.points(player.points)}
      className={cn('font-display text-gold-ink', compact ? 'text-xl' : 'text-3xl')}
    >
      {player.points}
    </span>
  )
  return (
    <section
      aria-label={player.name}
      aria-current={active || undefined}
      className={cn(
        '@container relative min-w-0 rounded-md border',
        active
          ? 'surface-vellum border-gold shadow-chip ring-1 ring-gold'
          : 'surface-table border-line bg-raised!',
        compact ? 'px-2 py-1.5' : 'p-3',
        className
      )}
    >
      <PlayerBand colour={player.colour} />
      <div className={cn('flex items-center gap-2', !compact && 'flex-wrap gap-y-0')}>
        <Crest
          colour={player.colour}
          seal={compact}
          className={cn(compact ? 'h-[24px]' : 'h-[40px]', offline && 'opacity-50')}
        />
        <div className={cn('min-w-0 flex-1', !compact && 'basis-20')}>
          <p
            className={cn(
              'font-bold',
              compact ? 'truncate text-sm' : 'line-clamp-2 text-lg leading-6'
            )}
          >
            {player.name}
          </p>
          {!compact && (
            <p className="mt-0.5 flex min-h-5 flex-wrap items-center gap-x-2">
              <RoadPattern colour={player.colour} className={cn(status && '@max-[13rem]:hidden')} />
              {status}
            </p>
          )}
        </div>
        {!compact && points}
      </div>
      <div
        className={cn(
          'flex flex-wrap items-center justify-between',
          compact ? 'mt-0.5 gap-x-1' : 'mt-1.5 max-w-52 gap-x-2'
        )}
      >
        {compact && points}
        <Stat icon="resource" value={player.cards} label={parts.cards(player.cards)} />
        {player.developments !== undefined && (
          <Stat
            icon="development"
            value={player.developments}
            label={parts.developments(player.developments)}
          />
        )}
        {!compact && (
          <>
            <Stat icon="knight" value={player.knights} label={parts.knights(player.knights)} />
            <Stat icon="road" value={player.road} label={parts.road(player.road)} />
          </>
        )}
      </div>
      {compact && status}
    </section>
  )
}
