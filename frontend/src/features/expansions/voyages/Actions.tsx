import { Button } from '@/components/ui/button'
import { HEX_SIDES, layoutOf } from '@/features/board/geometry'
import { hexName } from '@/features/board/names'
import { SheetIcon } from '@/features/game/hand/art'
import type { Play } from '@/features/game/screen/table'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { t } from '@/i18n/es'
import type { IconName } from '@/lib/art'
import type { Hex, PublicView, VoyagesGame, VoyagesMove } from '@/lib/engine/contract'
import { movesIn, send } from './moves'
import { landStep, sailStep, scoutStep } from './pieces'

const text = t.voyages.act

/** What a ship does where it is, with one tap. To sail, to scout and to found a settlement need a place. */
const ACTIONS = {
  storm: 'voyages/storm',
  land_crew: 'voyages/crew',
  give_crate: 'voyages/crate',
  pick_bloom: 'voyages/bloom',
  cure: 'voyages/cure',
  chase: 'voyages/raider',
} satisfies Partial<Record<VoyagesMove['type'], IconName>>
type Action = Extract<VoyagesMove, { type: keyof typeof ACTIONS }>
const isAction = (move: VoyagesMove): move is Action => move.type in ACTIONS

/** The hex that an action is about. */
const targetOf = (move: Action, game: VoyagesGame): Hex | null =>
  move.type === 'chase' ? game.raiders[move.raider].hex : move.hex

/** What each action is called, so that no two buttons read the same. */
function labelOf(move: Action, all: Action[], view: PublicView, game: VoyagesGame, seat: number) {
  const label = text[move.type]
  const same = all.filter(({ type }) => type === move.type)
  // Every ship beside the den storms it, so that it belongs to none of them.
  if (move.type === 'storm') {
    const place = hexName(view.board, move.hex)
    return same.length > 1 ? text.of(label, place) : label
  }
  if (move.type === 'chase' && game.raiders.length > 1) {
    return text.byShip(move.ship + 1, text.chaseNumber(move.raider + 1))
  }
  const { ships } = game.players[seat]
  const target = targetOf(move, game)
  const isOneOfSeveral =
    same.filter(one => one.type !== 'storm' && one.ship === move.ship).length > 1
  const { neighbours } = layoutOf(view.board).map.hexes[ships[move.ship].hex]
  const side = target !== null && HEX_SIDES.at(neighbours.indexOf(target))
  const named =
    isOneOfSeveral && target !== null
      ? text.at(label, neighbours.includes(target) && side ? t.board.towards(side) : null)
      : label
  const isOnlyShip = all.every(one => one.type === 'storm' || one.ship === move.ship)
  return isOnlyShip ? named : text.byShip(move.ship + 1, named)
}

/** To sail, to scout, and what the ships can do where they are. */
export function Actions({
  play,
  className,
  onPlace,
}: {
  play: Play
  className?: string
  onPlace: (piece: string) => void
}) {
  const { seat, public: view } = play.view
  if (view.expansion?.type !== 'voyages') return null
  const { game } = view.expansion
  if (game.players[seat].ships.length === 0) return null
  const own = (play.moves?.moves ?? []).flatMap(move =>
    move.type === 'expansion' && move.move.type === 'voyages' ? [{ ...move, move: move.move }] : []
  )
  const steps = [
    ['sail', 'voyages/sail', sailStep(own)],
    ['scout', 'voyages/mission-charts', scoutStep(own)],
    ['found', 'voyages/settlers', landStep(own)],
  ] as const
  const actions = movesIn(play.moves?.moves ?? []).filter(isAction)
  return (
    <>
      {steps.map(
        ([name, icon, step]) =>
          // To sail is what ships are for: its button stays, and waits.
          (step || name === 'sail') && (
            <Button
              key={name}
              variant="secondary"
              className={className}
              disabled={step === null || play.busy}
              onClick={() => step && onPlace(step)}
            >
              <SheetIcon name={icon} className="size-6 shrink-0" />
              {text[name]}
            </Button>
          )
      )}
      {actions.map((move, place) => (
        <MoveButton
          // By its place: what slides under a finger is another button, which takes no press at first.
          key={place}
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
    </>
  )
}
