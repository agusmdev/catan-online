import { UserIcon } from 'lucide-react'
import { Crest, PlayerBand } from '@/components/Crest'
import { GameIcon } from '@/components/GameIcon'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { t } from '@/i18n/es'
import type { Who } from '@/i18n/es/status'
import { cn } from '@/lib/utils'
import type { PublicPlayer, PublicView } from '@/lib/engine/contract'
import type { GamePlayer, Reaction } from '@/lib/socket/messages'
import { SheetIcon } from '../hand/art'
import { ClockBadge } from './ClockBadge'
import { clockText, useSecondsUntil, type ArrivedClocks } from './clocks'
import { pointsOf } from './points'
import { ReactionBubble } from './Reactions'

export interface PlayerPlateProps {
  view: PublicView
  player: GamePlayer
  who: Who
  clocks: ArrivedClocks
  /** Points of my hidden cards. Only the reader's own plate has them. */
  hiddenPoints?: number
  /** The server stopped the game: nobody plays now. */
  stopped?: boolean
  /** What the player just said. The parent takes it away after a few seconds. */
  reaction?: Reaction | null
  onOpen: () => void
  className?: string
}

/** A bot plays the seat, from the start or in place of the person. */
export const isBot = (player: GamePlayer) => player.type === 'bot' || player.control.type === 'bot'

const graceOf = (player: GamePlayer) =>
  player.type === 'person' && player.control.type === 'grace' ? player.control : null

function Stat({
  icon,
  value,
  label,
  award,
}: {
  icon: React.ReactNode
  value: number
  label: string
  /** The name of the award this number holds. */
  award?: string | false
}) {
  return (
    <span
      className={cn(
        'inline-flex h-6 items-center gap-0.5 rounded-sm text-sm',
        award && 'art border border-quill bg-gold px-1 font-bold text-ink @max-[13rem]:px-0.5'
      )}
    >
      {award && <SheetIcon name="host" className="size-3.5 @max-[13rem]:hidden" />}
      <span className={cn('*:size-4.5 @max-[13rem]:*:size-4', !award && 'text-muted-foreground')}>
        {icon}
      </span>
      <span aria-hidden>{value}</span>
      <span className="sr-only">
        {label}. {award && `${award}.`}
      </span>
    </span>
  )
}

/** Away, but no bot is coming yet (WS-CLOCK-4). */
export function Offline() {
  return (
    <span className="inline-flex items-center gap-1 font-bold whitespace-nowrap text-link">
      <SheetIcon name="connection-lost" className="size-4" />
      {t.status.player.offline}
    </span>
  )
}

export function Grace({ botAt, clocks }: { botAt: number; clocks: ArrivedClocks }) {
  const seconds = useSecondsUntil(botAt, clocks)
  return (
    <span className="inline-flex items-center gap-1 font-bold whitespace-nowrap text-link">
      <SheetIcon name="connection-lost" className="size-4" />
      <span aria-hidden>{t.status.player.botIn(clockText(seconds))}</span>
      <span className="sr-only">{t.status.player.botInLabel(t.status.clock.spoken(seconds))}</span>
    </span>
  )
}

/** One line: the most urgent thing to know about this player. */
function State({
  view,
  player,
  who,
  clocks,
}: Pick<PlayerPlateProps, 'view' | 'player' | 'who' | 'clocks'>) {
  const text = t.status.player
  const { phase, must_act: mustAct } = view
  const { seat } = player
  if (phase.type === 'finished')
    return phase.winner === seat ? (
      <span className="font-bold text-gold-ink">{text.winner}</span>
    ) : null

  const grace = graceOf(player)
  const isOffline =
    player.type === 'person' && !player.connected && player.control.type === 'player'
  const isWaitedFor = mustAct.includes(seat)
  const onTurn = isOnTurn(view, seat)
  return (
    <>
      {grace ? (
        <Grace botAt={grace.bot_at} clocks={clocks} />
      ) : isOffline ? (
        <Offline />
      ) : (
        (onTurn || isWaitedFor) && (
          <span className="truncate font-bold">{onTurn ? text.onTurn : text.pending}</span>
        )
      )}
      {/* A paused clock says no more than the grace time next to it. */}
      {isWaitedFor && !grace && !isOffline && <ClockBadge seat={seat} who={who} clocks={clocks} />}
    </>
  )
}

/** The seat whose turn it is, in setup too. */
export function isOnTurn({ phase }: PublicView, seat: number) {
  if ('turn' in phase) return phase.turn.active === seat
  return 'active' in phase && phase.active === seat
}

/** Bot, guest or neither: an icon, and the word where there is room. */
function Kind({ player }: { player: GamePlayer }) {
  const text = t.status.player
  const kind = isBot(player)
    ? {
        icon: <SheetIcon name="bot" className="size-4" />,
        label: player.type === 'bot' ? text.bot : text.botPlays,
      }
    : player.type === 'person' && player.player.is_guest
      ? { icon: <UserIcon aria-hidden className="size-4 shrink-0" />, label: text.guest }
      : null
  const isAway = player.type === 'person' && !player.connected && !isBot(player)
  if (!kind || isAway) return null
  return (
    <span className="inline-flex items-center gap-1 text-sm text-muted-foreground">
      {kind.icon}
      <span className="@max-[13rem]:sr-only">{kind.label}</span>
    </span>
  )
}

/**
 * One player: who, points, cards, Knights, route, awards, and the state of the seat.
 * Size: from 9.5rem wide. 6rem high.
 */
export function PlayerPlate({
  view,
  player,
  who,
  clocks,
  hiddenPoints = 0,
  stopped = false,
  reaction,
  onOpen,
  className,
}: PlayerPlateProps) {
  const text = t.status.player
  const { seat } = player
  const facts: PublicPlayer = view.players[seat]
  const points = pointsOf(view, seat)
  const onTurn = !stopped && isOnTurn(view, seat)

  return (
    <li
      data-plate={seat}
      aria-current={onTurn || undefined}
      className={cn(
        '@container relative min-w-0 rounded-md border px-2 py-1.5',
        onTurn
          ? 'surface-vellum border-gold shadow-chip ring-1 ring-gold'
          : 'surface-table border-line bg-raised!',
        className
      )}
    >
      <PlayerBand colour={facts.colour} />
      <div className="flex items-start gap-3">
        {/* The avatar's own crest would hide a portrait this small. */}
        <span className="relative mt-0.5 shrink-0">
          <PlayerAvatar name={who.name} className="block size-9" />
          <Crest colour={facts.colour} className="absolute -right-2 -bottom-1.5 h-5.5" />
        </span>
        <div className="min-w-0 flex-1">
          {/* The whole name, never "…": two long names may differ only at the end. */}
          <p className="text-sm leading-4.5 font-bold wrap-anywhere">{who.name}</p>
        </div>
        <p className="flex shrink-0 items-baseline font-display text-xl text-gold-ink">
          <span aria-hidden>
            {points}
            {hiddenPoints > 0 && <span className="font-sans text-sm">+{hiddenPoints}</span>}
          </span>
          <span className="sr-only">
            {text.points(points)}
            {hiddenPoints > 0 && ` ${text.hiddenPoints(hiddenPoints)}`}.
          </span>
        </p>
      </div>
      <div className="mt-1 flex h-6 items-center gap-2 text-sm">
        {who.me && <span className="text-muted-foreground">{text.you}</span>}
        <Kind player={player} />
        {!stopped && <State view={view} player={player} who={who} clocks={clocks} />}
      </div>
      <div className="flex max-w-60 flex-wrap items-center justify-between">
        <Stat
          icon={<SheetIcon name="hand" />}
          value={facts.resource_cards}
          label={text.handCards(facts.resource_cards)}
        />
        <Stat
          icon={<GameIcon name="development" />}
          value={facts.development_cards}
          label={text.development(facts.development_cards)}
        />
        <Stat
          icon={<SheetIcon name="knight" />}
          value={facts.played.knight}
          label={text.knights(facts.played.knight)}
          award={view.largest_army === seat && t.game.award.largest_army}
        />
        <Stat
          icon={<GameIcon name="road" />}
          value={facts.route_length}
          label={text.routeLength(facts.route_length)}
          award={view.longest_road === seat && t.game.award.longest_road}
        />
      </div>
      <button
        type="button"
        aria-label={text.details(who.name)}
        onClick={onOpen}
        className="focus-ring absolute inset-0 rounded-md transition-colors duration-press hover:bg-wash"
      />
      {reaction && <ReactionBubble reaction={reaction} name={who.name} />}
    </li>
  )
}
