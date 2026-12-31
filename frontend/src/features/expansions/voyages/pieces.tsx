import { layoutOf } from '@/features/board/geometry'
import { Sprite } from '@/features/board/Sprite'
import { SheetIcon } from '@/features/game/hand/art'
import { t } from '@/i18n/es'
import type { Density, IconName, SpriteName } from '@/lib/art'
import {
  RESOURCE_VALUES,
  type Colour,
  type Hex,
  type PublicView,
  type Resource,
  type VoyagesGame,
  type VoyagesGoods,
  type VoyagesMove,
} from '@/lib/engine/contract'
import type {
  ExpansionPieces,
  MoveOf,
  PieceOffer,
  PiecePlace,
  PieceSpot,
  SeatViewOf,
} from '../parts'
import { COSTS, NUMBERS } from './rules'

const text = t.voyages.piece

type Moves = readonly MoveOf<'voyages'>[]
type View = SeatViewOf<'voyages'>
type Kind = VoyagesMove['type']
type Of<Type extends Kind> = Extract<VoyagesMove, { type: Type }>

/** The moves of one kind, each with what wraps it. */
const find = <Type extends Kind>(moves: Moves, type: Type) =>
  moves.flatMap(move => {
    const own = move.move.move
    return own.type === type ? [{ own: own as Of<Type>, move }] : []
  })

const shipsOf = ({ seat, public: { expansion } }: View) => expansion.game.players[seat].ships

/** `sail:1` is a step of ship 1, `crate:wool` a crate of wool, `raider:0` the raider 0. */
const split = (piece: string): [name: string, of: string] => {
  const [name, of = ''] = piece.split(':')
  return [name, of]
}

const isGoods = (goods: VoyagesGoods, name: string, of: string) =>
  goods.type === name && (goods.type !== 'crate' || goods.resource === of)

/** Which ships can go on or found a settlement. */
const movingShips = (moves: Moves) => [...new Set(find(moves, 'sail').map(({ own }) => own.ship))]

/**
 * A raider that is on the map is chosen first, and then where it goes. One that hides comes out where
 * the player says (R-VOY-26).
 */
function raiderPlaces(moves: Moves, { public: { expansion } }: View): PiecePlace[] {
  const { raiders } = expansion.game
  const hiding = raiders.indexOf(null)
  const chosen: PiecePlace[] = raiders.flatMap((hex, raider) =>
    hex === null ? [] : [{ at: 'hex', id: hex, next: `raider:${raider}` }]
  )
  return [...chosen, ...(hiding < 0 ? [] : raiderGoals(moves, hiding))]
}

const raiderGoals = (moves: Moves, raider: number): PiecePlace[] =>
  find(moves, 'move_raider').flatMap(({ own, move }) =>
    own.raider === raider ? [{ at: 'hex', id: own.hex, move }] : []
  )

function places(piece: string, moves: Moves, view: View): PiecePlace[] {
  const [name, of] = split(piece)
  switch (name) {
    case 'wharf':
      return find(moves, 'build_wharf').map(({ own, move }) => ({
        at: 'corner',
        id: own.corner,
        move,
      }))
    case 'ship':
      return find(moves, 'build_ship').map(({ own, move }) => ({ at: 'hex', id: own.hex, move }))
    case 'first-ship':
      return find(moves, 'place_ship').map(({ own, move }) => ({ at: 'hex', id: own.hex, move }))
    case 'settlers':
    case 'crew':
    case 'crate':
      return find(moves, 'load').flatMap(({ own, move }) =>
        isGoods(own.cargo, name, of) ? [{ at: 'hex', id: shipsOf(view)[own.ship].hex, move }] : []
      )
    case 'fleet': {
      const ships = movingShips(moves).map(
        (ship): PiecePlace => ({
          at: 'hex',
          id: shipsOf(view)[ship].hex,
          next: `sail:${ship}`,
        })
      )
      // Two ships may reach the same corner. Any of them founds the same settlement.
      const corners = new Map(find(moves, 'found').map(({ own, move }) => [own.corner, move]))
      return [
        ...ships,
        ...[...corners].map(([id, move]): PiecePlace => ({ at: 'corner', id, move })),
      ]
    }
    case 'sail':
      return find(moves, 'sail').flatMap(({ own, move }) =>
        own.ship === Number(of) ? [{ at: 'hex', id: own.hex, move }] : []
      )
    case 'raider':
      return of ? raiderGoals(moves, Number(of)) : raiderPlaces(moves, view)
    default:
      return []
  }
}

function sign(name: IconName) {
  return function Sign({ className }: { className?: string }) {
    return <SheetIcon name={name} className={className} />
  }
}
const ICON = {
  wharf: sign('voyages/wharf'),
  ship: sign('voyages/ship'),
  settlers: sign('voyages/settlers'),
  crew: sign('voyages/crew'),
  crate: sign('voyages/crate'),
}

const crateOf = (resource: Resource): PieceOffer => ({
  piece: `crate:${resource}`,
  name: text.crateOf(resource),
  icon: ICON.crate,
  cost: { [resource]: NUMBERS.crate_cards },
  needs: text.needs.load,
})

function offers({ seat, own, public: { buildings, expansion } }: View): PieceOffer[] {
  const { ships } = expansion.game.players[seat]
  const wharves = buildings.filter(one => one?.seat === seat && one.piece === 'wharf').length
  const offer = (piece: 'wharf' | 'ship' | 'settlers' | 'crew', left?: number): PieceOffer => ({
    piece,
    name: text.name[piece],
    icon: ICON[piece],
    cost: COSTS[piece],
    needs: text.needs[piece === 'crew' || piece === 'settlers' ? 'load' : piece],
    ...(left !== undefined && { left }),
  })
  return [
    offer('wharf', NUMBERS.wharves - wharves),
    offer('ship', NUMBERS.ships - ships.length),
    ...(ships.length > 0
      ? [
          offer('settlers'),
          offer('crew'),
          // Of each resource only when there is enough for one: five rows would say little.
          ...RESOURCE_VALUES.filter(resource => own.resources[resource] >= NUMBERS.crate_cards).map(
            crateOf
          ),
        ]
      : []),
  ]
}

/** Everything that stands on a sea hex: ships in the order of the seats, and raiders. */
export function onSea({ players, raiders }: VoyagesGame, hex: Hex) {
  const ships = players.flatMap((player, seat) =>
    player.ships.flatMap((ship, number) => (ship.hex === hex ? [{ seat, number, ship }] : []))
  )
  return { ships, raider: raiders.indexOf(hex) }
}

/** What goes on an offered place, by its name in the 3D models, or null when it is there already. */
export function ghostPiece({ at, piece }: PieceSpot) {
  const [name] = split(piece)
  if (at === 'corner') return name === 'fleet' ? 'settlement' : 'wharf'
  if (name === 'raider') return 'raider'
  return name === 'ship' || name === 'first-ship' || name === 'sail' ? 'voyager' : null
}

/** The piece as it will stand. To load shows nothing: the ship is there already. */
function Ghost({
  spot,
  view,
  colour,
  density,
}: {
  spot: PieceSpot
  view: PublicView
  colour: Colour
  density: Density
}) {
  const { cornerPoints, hexCentres } = layoutOf(view.board)
  const piece = ghostPiece(spot)
  const sprite: SpriteName | null =
    piece === 'settlement'
      ? `pieces/settlement-${colour}`
      : piece === 'raider'
        ? 'voyages/raider'
        : piece && `voyages/${piece}-${colour}`
  return (
    sprite && (
      <Sprite
        name={sprite}
        {...(spot.at === 'corner' ? cornerPoints : hexCentres)[spot.id]}
        density={density}
      />
    )
  )
}

/** The ship of the player whose turn it is that leaves its hex for another, or null. */
export const leavingShip = (placing: string | null): number | null => {
  const [name, of] = split(placing ?? '')
  return name === 'sail' ? Number(of) : null
}
/** The raider that leaves its hex, or null. */
export const leavingRaider = (placing: string | null): number | null => {
  const [name, of] = split(placing ?? '')
  return name === 'raider' && of ? Number(of) : null
}

export const pieces: ExpansionPieces<'voyages'> = {
  offers,
  asked({ phase }, view, moves) {
    if (phase.type === 'move_raider') {
      const { raiders } = view.public.expansion.game
      return raiders.length === 1 ? 'raider:0' : 'raider'
    }
    if (phase.type !== 'voyage') return null
    const ships = movingShips(moves)
    const canFound = find(moves, 'found').length > 0
    if (ships.length === 0 && !canFound) return null
    // The only thing to choose is where it goes.
    return ships.length === 1 && !canFound ? `sail:${ships[0]}` : 'fleet'
  },
  askedInstead({ public: { phase } }) {
    if (phase.type === 'setup_settlement' && phase.round === 1) return 'first-wharf'
    return phase.type === 'setup_road' && phase.round === 1 ? 'first-ship' : null
  },
  asSettlement: ['first-wharf'],
  places,
  text(piece) {
    const [name, of] = split(piece)
    if (name === 'crate') return text.load(text.crateOf(of as Resource))
    if (name === 'settlers' || name === 'crew') return text.load(text.name[name])
    if (name === 'raider') return of ? text.raider : text.anyRaider
    if (name === 'sail') return text.sail
    if (name === 'fleet') return text.fleet
    if (name === 'first-wharf') return text.firstWharf
    return name === 'wharf' ? text.wharf : text.ship
  },
  Ghost,
}
