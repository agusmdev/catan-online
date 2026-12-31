import { useState } from 'react'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { hasBaseExtras, hasLongestRoad, partsOf } from '@/features/expansions/registry'
import { PersonActions } from '@/features/moderation/PersonActions'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import { AWARD_VALUES, type PublicView, type Seat, type View } from '@/lib/engine/contract'
import type { GamePlayer, Reaction } from '@/lib/socket/messages'
import { AwardPicture } from '../hand/art'
import type { Avatar } from '@/types/user'
import type { ArrivedClocks } from './clocks'
import { whoIs } from './names'
import { PlayerPlate } from './PlayerPlate'
import { pointsOf } from './points'
import { SeatNote } from './SeatNote'

function controlText(player: GamePlayer) {
  const text = t.status.details
  if (player.type === 'bot') return text.bot[player.level]
  if (player.control.type === 'grace') return text.grace
  if (player.control.type === 'bot') return text.bot[player.control.reason]
  return player.player.is_guest ? text.guest : text.person
}

/** Every number of a plate with its word: on a phone the plate has only icons. */
function PlayerDetails({
  view,
  player,
  ownPoints,
}: {
  view: PublicView
  player: GamePlayer
  ownPoints: number | null
}) {
  const text = t.status.details
  const facts = view.players[player.seat]
  const isFinished = view.phase.type === 'finished'
  const awards = AWARD_VALUES.filter(award => view[award] === player.seat)
  const hasExtras = hasBaseExtras(view)
  const parts = view.expansion && partsOf(view.expansion)
  const expansion: [string, React.ReactNode][] = parts?.SeatNote
    ? [[parts.name, <SeatNote key="note" view={view} seat={player.seat} />]]
    : []
  const rows: [label: string, value: React.ReactNode][] = [
    // At the end everything counts and is on the table (R-WIN-6).
    [isFinished ? text.finalPoints : text.points, pointsOf(view, player.seat)],
    ...(ownPoints === null || isFinished ? [] : [[text.ownPoints, ownPoints] as [string, number]]),
    [text.handCards, facts.resource_cards],
    ...(hasExtras
      ? ([
          [text.development, facts.development_cards],
          [text.knights, facts.played.knight],
        ] as [string, number][])
      : []),
    ...(hasLongestRoad(view)
      ? ([[text.longestRoute, facts.route_length]] as [string, number][])
      : []),
    [
      text.left,
      text.pieces(facts.roads_left, facts.settlements_left, hasExtras ? facts.cities_left : null),
    ],
    ...expansion,
    [text.colour, t.status.player.colour[facts.colour]],
    [text.control, controlText(player)],
  ]
  return (
    <>
      {awards.length > 0 && (
        <ul aria-label={text.awards} className="flex flex-wrap gap-x-5 gap-y-2">
          {awards.map(award => (
            <li key={award} className="flex items-center gap-2 font-bold">
              <AwardPicture award={award} />
              {t.game.award[award]}
            </li>
          ))}
        </ul>
      )}
      <dl className="divide-y divide-line">
        {rows.map(([label, value]) => (
          <div key={label} className="flex justify-between gap-4 py-1.5">
            <dt className="shrink-0 text-muted-foreground">{label}</dt>
            <dd className="text-right font-bold text-balance first-letter:uppercase">{value}</dd>
          </div>
        ))}
      </dl>
    </>
  )
}

interface PlayerDialogProps {
  view: View
  /** By seat, from `seatNames`. */
  names: string[]
  /** Closed without one. */
  player: GamePlayer | undefined
  /** The game on the server, for blocks and reports. Without it, neither is offered. */
  gameId?: string
  onClose: () => void
}

/** Everything that may be known about one player, in words. */
export function PlayerDialog({ view, names, player, gameId, onClose }: PlayerDialogProps) {
  const own = view.type === 'seat' ? view : null
  return (
    <Dialog open={player !== undefined} onOpenChange={onClose}>
      {player && (
        <DialogContent aria-describedby={undefined}>
          <DialogHeader className="flex-row items-center gap-4">
            <PlayerAvatar
              name={names[player.seat]}
              colour={view.public.players[player.seat].colour}
              avatar={player.type === 'person' ? (player.player.avatar as Avatar) : undefined}
            />
            <DialogTitle className="min-w-0 wrap-anywhere">{names[player.seat]}</DialogTitle>
          </DialogHeader>
          <PlayerDetails
            view={view.public}
            player={player}
            ownPoints={own?.seat === player.seat ? own.own.points : null}
          />
          {gameId && player.type === 'person' && player.player.user_id && (
            <PersonActions
              person={{ id: player.player.user_id, name: player.player.display_name }}
              // Who only watches chooses one of the games that they played together.
              gameId={own ? gameId : undefined}
            />
          )}
        </DialogContent>
      )}
    </Dialog>
  )
}

interface PlayerListProps {
  view: View
  players: GamePlayer[]
  /** By seat, from `seatNames`. */
  names: string[]
  clocks: ArrivedClocks
  /** What each seat just said. The parent removes it after a few seconds. */
  reactions?: Partial<Record<Seat, Reaction>>
  /** The server stopped the game (`outcome.ending`). */
  stopped?: boolean
  /** Only these seats, such as my rivals. Without it, all. */
  seats?: Seat[]
  /** The game on the server, for blocks and reports. Without it, neither is offered. */
  gameId?: string
  className?: string
}

/**
 * The players in seat order. Tap one to read every number with its word.
 * Size: two columns from 19rem, four from 44rem, one below 19rem (a side column).
 * With four players: 12.5rem high in two columns, 6rem in four, 26rem in one.
 */
export function PlayerList({
  view,
  players,
  names,
  clocks,
  reactions = {},
  stopped,
  seats,
  gameId,
  className,
}: PlayerListProps) {
  const [open, setOpen] = useState<Seat | null>(null)
  const me = view.type === 'seat' ? view.seat : null
  const ownPoints = view.type === 'seat' ? view.own.points : null
  const opened = players.find(({ seat }) => seat === open)
  const shown = players.filter(({ seat }) => !seats || seats.includes(seat))

  return (
    <div className={cn('@container', className)}>
      <ol
        aria-label={t.status.player.list}
        className="grid gap-2 @min-[19rem]:grid-cols-2 @min-[44rem]:auto-cols-fr @min-[44rem]:grid-flow-col @min-[44rem]:grid-cols-none"
      >
        {shown.map(player => {
          const { seat } = player
          const shownPoints = pointsOf(view.public, seat)
          return (
            <PlayerPlate
              key={seat}
              view={view.public}
              player={player}
              who={whoIs(names, me, seat)}
              clocks={clocks}
              hiddenPoints={
                seat === me && ownPoints !== null ? Math.max(0, ownPoints - shownPoints) : 0
              }
              stopped={stopped}
              reaction={reactions[seat]}
              onOpen={() => setOpen(seat)}
            />
          )
        })}
      </ol>
      <PlayerDialog {...{ view, names, gameId }} player={opened} onClose={() => setOpen(null)} />
    </div>
  )
}
