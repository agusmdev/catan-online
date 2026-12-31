import { Crest } from '@/components/Crest'
import { HEX_SIDES, layoutOf } from '@/features/board/geometry'
import { SheetIcon } from '@/features/game/hand/art'
import type { Play } from '@/features/game/screen/table'
import { MainAction } from '@/features/game/status/TurnBar'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { t } from '@/i18n/es'
import type { IconName } from '@/lib/art'
import type { Hex, PublicView, VoyagesGame, VoyagesMove } from '@/lib/engine/contract'
import { movesIn, send } from './moves'
import { Overboard } from './Overboard'

const text = t.voyages.act

/** What a ship does where it is, with one tap. To sail and to found a settlement need a place. */
const ACTIONS = {
  land_crew: 'voyages/crew',
  give_crate: 'voyages/crate',
  pick_bloom: 'voyages/bloom',
  deliver_bloom: 'voyages/infirmary',
  chase: 'voyages/raider',
  fair_wind: 'voyages/fair-wind',
} satisfies Partial<Record<VoyagesMove['type'], IconName>>
type Action = Extract<VoyagesMove, { type: keyof typeof ACTIONS }>
const isAction = (move: VoyagesMove): move is Action => move.type in ACTIONS

/** The hex that an action is about, if it is about one. */
function targetOf(move: Action, game: VoyagesGame): Hex | null {
  if (move.type === 'chase') return game.raiders[move.raider]
  return 'hex' in move ? move.hex : null
}

/** Whom the raider robs. */
function RaidButtons({ play, className }: { play: Play; className?: string }) {
  const { players } = play.view.public
  return movesIn(play.moves?.moves ?? []).map(move => {
    if (move.type !== 'raid') return null
    const { colour, resource_cards: cards } = players[move.seat]
    return (
      <MoveButton
        key={move.seat}
        variant="secondary"
        className={className}
        aria-label={text.raid(play.names[move.seat], cards)}
        move={send(move)}
        busy={play.busy}
        onMove={play.send}
      >
        <Crest colour={colour} className="h-7 shrink-0" />
        <span className="min-w-0 truncate">{play.names[move.seat]}</span>
      </MoveButton>
    )
  })
}

/** What each action is called, so that no two buttons read the same. */
function labelOf(move: Action, all: Action[], view: PublicView, game: VoyagesGame, seat: number) {
  const target = targetOf(move, game)
  const isOneOfSeveral =
    all.filter(({ type, ship }) => type === move.type && ship === move.ship).length > 1
  let label: string = text[move.type]
  if (isOneOfSeveral && target !== null) {
    const { neighbours } = layoutOf(view.board).map.hexes[game.players[seat].ships[move.ship].hex]
    const side = HEX_SIDES.at(neighbours.indexOf(target))
    label = text.at(label, neighbours.includes(target) && side ? t.board.towards(side) : null)
  }
  const isOnlyShip = all.every(({ ship }) => ship === move.ship)
  return isOnlyShip ? label : text.of(move.ship + 1, label)
}

/** Whom the raider robs, or what the ships can do where they are and the end of the turn. */
export function PhaseButtons({ play, className }: { play: Play; className?: string }) {
  const { seat, public: view } = play.view
  if (view.expansion?.type !== 'voyages') return null
  const { game } = view.expansion
  const actions = movesIn(play.moves?.moves ?? []).filter(isAction)
  return (
    <>
      <RaidButtons play={play} className={className} />
      {actions.map(move => (
        <MoveButton
          key={JSON.stringify(move)}
          variant="secondary"
          className={className}
          move={send(move)}
          busy={play.busy}
          onMove={play.send}
        >
          <SheetIcon name={ACTIONS[move.type]} className="size-6 shrink-0" />
          {labelOf(move, actions, view, game, seat)}
        </MoveButton>
      ))}
      <Overboard play={play} className={className} />
      <MainAction legal={play.moves} busy={play.busy} onMove={play.send} className={className} />
    </>
  )
}
