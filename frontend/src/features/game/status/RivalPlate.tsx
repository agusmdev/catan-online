import { PlayerPlate } from '@/components/PlayerPlate'
import { hasDevelopments } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import type { PublicView } from '@/lib/engine/contract'
import type { GamePlayer } from '@/lib/socket/messages'
import { SheetIcon } from '../hand/art'
import type { ArrivedClocks } from './clocks'
import { Grace, isOnTurn, Offline } from './PlayerPlate'
import { pointsOf } from './points'

interface RivalPlateProps {
  view: PublicView
  player: GamePlayer
  name: string
  clocks: ArrivedClocks
  /** The server stopped the game: nobody plays now. */
  stopped?: boolean
}

/** One rival on a phone: the same news about the seat as the large plate, in one short line. */
export function RivalPlate({ view, player, name, clocks, stopped = false }: RivalPlateProps) {
  const text = t.status.player
  const { seat } = player
  const facts = view.players[seat]
  const isOver = stopped || view.phase.type === 'finished'
  const onTurn = !isOver && isOnTurn(view, seat)
  const control = player.type === 'person' ? player.control : null
  const isAway = player.type === 'person' && !player.connected

  const status = isOver ? null : control?.type === 'grace' ? (
    <Grace botAt={control.bot_at} clocks={clocks} />
  ) : control?.type === 'bot' ? (
    <span className="inline-flex items-center gap-1 font-bold">
      <SheetIcon name="bot" className="size-4" />
      {text.botPlays}
    </span>
  ) : isAway ? (
    <Offline />
  ) : onTurn ? (
    <span className="font-bold text-link">{text.onTurn}</span>
  ) : view.must_act.includes(seat) ? (
    <span className="font-bold">{text.pending}</span>
  ) : null

  return (
    <PlayerPlate
      compact
      active={onTurn}
      offline={isAway && !isOver}
      // Three rivals at 360 px: the words get the room of the icon.
      status={status && <span className="text-sm @max-[6.75rem]:[&_svg]:hidden">{status}</span>}
      player={{
        name,
        colour: facts.colour,
        points: pointsOf(view, seat),
        cards: facts.resource_cards,
        developments: hasDevelopments(view) ? facts.development_cards : undefined,
        knights: facts.played.knight,
        road: facts.route_length,
      }}
    />
  )
}
