import { layoutOf, type Point } from '@/features/board/geometry'
import { Sprite } from '@/features/board/Sprite'
import { SheetIcon } from '@/features/game/hand/art'
import { t } from '@/i18n/es'
import { BOARD_ART, type Density, type IconName, type SpriteName } from '@/lib/art'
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
import { holdsFor, loadOf } from './fleet'
import { COSTS, FRESH, hasCrews, hasMission, NUMBERS } from './rules'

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

/** The ships with an uncharted hex beside them that they have the range for. */
const scouts = (moves: Moves) => [...new Set(find(moves, 'chart').map(({ own }) => own.ship))]

/** Which ships can go on. */
const movingShips = (moves: Moves) => [...new Set(find(moves, 'sail').map(({ own }) => own.ship))]

/** A ship of the player as a place, with what tells it from their other ones. */
function shipPlace(view: View, ship: number) {
  const { hex, cargo } = shipsOf(view)[ship]
  return { at: 'hex' as const, id: hex, name: text.shipNamed(ship + 1, cargo) }
}

/** The moves that found a settlement, by corner. */
function founders(moves: Moves) {
  const all = find(moves, 'found')
  return [...new Set(all.map(({ own }) => own.corner))].map(corner => ({
    corner,
    by: all.filter(({ own }) => own.corner === corner),
  }))
}

/** What the player does first when they want to sail: they choose a ship, or if only one can go, where it goes. */
export function sailStep(moves: Moves): string | null {
  const ships = movingShips(moves)
  if (ships.length === 0) return null
  return ships.length === 1 ? `sail:${ships[0]}` : 'fleet'
}

/** Settlers go ashore where they are: that needs a corner and no range. */
export const landStep = (moves: Moves): string | null =>
  find(moves, 'found').length > 0 ? 'landing' : null

/** The same to chart a hex: two ships beside one unknown coast do not scout it alike. */
export function scoutStep(moves: Moves): string | null {
  const ships = scouts(moves)
  if (ships.length === 0) return null
  return ships.length === 1 ? `scout:${ships[0]}` : 'scouts'
}

/**
 * A raider that is on the map is chosen first, and then where it goes. One that hides comes out where
 * the player says (R-VOY-126).
 */
function raiderPlaces(moves: Moves, { public: { expansion } }: View): PiecePlace[] {
  const { raiders } = expansion.game
  const hiding = raiders.findIndex(({ hex }) => hex === null)
  const chosen: PiecePlace[] = raiders.flatMap(({ hex }, raider) =>
    hex === null
      ? []
      : [{ at: 'hex', id: hex, name: text.raiderNamed(raider + 1), next: `raider:${raider}` }]
  )
  return [...chosen, ...(hiding < 0 ? [] : raiderGoals(moves, hiding))]
}

const raiderGoals = (moves: Moves, raider: number): PiecePlace[] =>
  find(moves, 'move_raider').flatMap(({ own, move }) =>
    own.raider === raider ? [{ at: 'hex', id: own.hex, move }] : []
  )

const feverPlaces = (moves: Moves): PiecePlace[] =>
  find(moves, 'bring_fever').map(({ own, move }) => ({ at: 'hex', id: own.hex, move }))

/** A raider on the sea or a fever on the land (R-VOY-125). With one raider there is nothing to choose first. */
function troublePlaces(moves: Moves, view: View): PiecePlace[] {
  const { raiders } = view.public.expansion.game
  const sea = raiders.length === 1 ? raiderGoals(moves, 0) : raiderPlaces(moves, view)
  return [...sea, ...feverPlaces(moves)]
}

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
        isGoods(own.cargo, name, of) ? [{ ...shipPlace(view, own.ship), move }] : []
      )
    case 'fleet':
      return movingShips(moves).map(ship => ({ ...shipPlace(view, ship), next: `sail:${ship}` }))
    case 'landing':
      return founders(moves).map(({ corner, by }) =>
        // Whose settlers go matters for where the others can land later.
        by.length > 1
          ? { at: 'corner', id: corner, next: `founder:${corner}` }
          : { at: 'corner', id: corner, move: by[0].move }
      )
    case 'founder':
      return find(moves, 'found').flatMap(({ own, move }) =>
        own.corner === Number(of) ? [{ ...shipPlace(view, own.ship), move }] : []
      )
    case 'sail':
      return find(moves, 'sail').flatMap(({ own, move }) =>
        own.ship === Number(of) ? [{ at: 'hex', id: own.hex, move }] : []
      )
    case 'scouts':
      return scouts(moves).map(ship => ({ ...shipPlace(view, ship), next: `scout:${ship}` }))
    case 'scout':
      return find(moves, 'chart').flatMap(({ own, move }) =>
        own.ship === Number(of) ? [{ at: 'hex', id: own.hex, move }] : []
      )
    case 'raider':
    case 'raider-or-hiding':
      return of ? raiderGoals(moves, Number(of)) : raiderPlaces(moves, view)
    case 'fever':
      return feverPlaces(moves)
    case 'trouble':
      return troublePlaces(moves, view)
    case 'nerevi':
      return find(moves, 'ask_nerevi').map(({ own, move }) => ({
        ...shipPlace(view, own.ship),
        move,
      }))
    case 'tirrun':
      return find(moves, 'ask_tirrun').map(({ own, move }) => ({ at: 'hex', id: own.hex, move }))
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
  nerevi: sign('voyages/nerevi'),
  tirrun: sign('voyages/tirrun'),
}

const crateOf = (resource: Resource): PieceOffer => ({
  piece: `crate:${resource}`,
  name: text.crateOf(resource),
  icon: ICON.crate,
  cost: { [resource]: NUMBERS.crate_cards },
})

/** What stands between a ship of the player and cargo that takes this many holds. */
function loadNeeds({ seat, public: { board, buildings, expansion } }: View, size: number): string {
  const { players, raiders } = expansion.game
  const { hexes } = layoutOf(board).map
  const isBlocked = players[seat].ships.some(
    ({ hex, cargo }) =>
      raiders.some(raider => raider.hex === hex) &&
      loadOf(cargo) + size <= NUMBERS.holds &&
      hexes[hex].corners.some(corner => buildings[corner]?.seat === seat)
  )
  return isBlocked ? text.needs.free : text.needs.load
}

function offers(view: View): PieceOffer[] {
  const { seat, own } = view
  const { buildings, expansion } = view.public
  const { scenario, players } = expansion.game
  const { ships, favours } = players[seat]
  // Of each resource only when there is enough for one: five rows would say little.
  const crates = RESOURCE_VALUES.filter(
    resource => own.resources[resource] >= NUMBERS.crate_cards
  ).map(resource => ({ ...crateOf(resource), needs: loadNeeds(view, NUMBERS.holds_other) }))
  const noCrate: PieceOffer = {
    piece: 'crate',
    name: text.anyCrate,
    icon: ICON.crate,
    cost: text.crateCost(NUMBERS.crate_cards),
    needs: text.needs.crate(NUMBERS.crate_cards),
  }
  const wharves = buildings.filter(one => one?.seat === seat && one.piece === 'wharf').length
  const offer = (piece: 'wharf' | 'ship' | 'settlers' | 'crew', left?: number): PieceOffer => ({
    piece,
    name: text.name[piece],
    icon: ICON[piece],
    cost: COSTS[piece],
    needs:
      piece === 'crew' || piece === 'settlers'
        ? loadNeeds(view, holdsFor(piece))
        : piece === 'ship' && ships.length >= wharves
          ? text.needs.berth
          : text.needs[piece],
    ...(left !== undefined && { left }),
  })
  // A favour is paid with itself (R-VOY-159). Those that need no place are in Shop.tsx.
  const favourOf = (piece: 'nerevi' | 'tirrun'): PieceOffer[] =>
    favours[piece] > 0
      ? [
          {
            piece,
            name: text.name[piece],
            icon: ICON[piece],
            cost: text.favour,
            needs: favours[piece] === FRESH ? text.needs.fresh : text.needs[piece],
          },
        ]
      : []
  return [
    ...favourOf('nerevi'),
    ...favourOf('tirrun'),
    offer('wharf', NUMBERS.wharves - wharves),
    offer('ship', NUMBERS.ships - ships.length),
    ...(ships.length > 0
      ? [
          offer('settlers'),
          ...(hasCrews(scenario) ? [offer('crew')] : []),
          // Only the villages want them.
          ...(hasMission(scenario, 'trust') ? (crates.length > 0 ? crates : [noCrate]) : []),
        ]
      : []),
  ]
}

/** Everything that stands on a sea hex: ships in the order of the seats, and raiders. */
export function onSea({ players, raiders }: VoyagesGame, hex: Hex) {
  const ships = players.flatMap((player, seat) =>
    player.ships.flatMap((ship, number) => (ship.hex === hex ? [{ seat, number, ship }] : []))
  )
  return { ships, raider: raiders.findIndex(raider => raider.hex === hex) }
}

/** Beside the disc of a hex, where the robber of the base game stands: there lies a fever. */
export const sickbed = ({ x, y }: Point): Point => ({
  x: x + BOARD_ART.robber[0],
  y: y + BOARD_ART.robber[1],
})

/** What goes on an offered place, by its name in the 3D models, or null when it is there already. */
export function ghostPiece({ at, id, piece }: PieceSpot, { board }: PublicView) {
  const [name] = split(piece)
  if (name === 'fever' || (name === 'trouble' && board.hexes[id].type === 'land')) return 'fever'
  if (at === 'corner') return name === 'wharf' || name === 'first-wharf' ? 'wharf' : 'settlement'
  if (name === 'raider' || name === 'raider-or-hiding' || name === 'trouble') return 'raider'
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
  const piece = ghostPiece(spot, view)
  const sprite: SpriteName | null =
    piece === 'settlement'
      ? `pieces/settlement-${colour}`
      : piece === 'raider' || piece === 'fever'
        ? `voyages/${piece}`
        : piece && `voyages/${piece}-${colour}`
  return (
    sprite && (
      <Sprite
        name={sprite}
        {...(spot.at === 'corner'
          ? cornerPoints[spot.id]
          : piece === 'fever'
            ? sickbed(hexCentres[spot.id])
            : hexCentres[spot.id])}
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
  asked({ phase }, view) {
    if (phase.type !== 'trouble') return null
    const { raiders, scenario } = view.public.expansion.game
    if (raiders.length === 0) return 'fever'
    if (hasMission(scenario, 'cures')) return 'trouble'
    const onMap = raiders.filter(({ hex }) => hex !== null).length
    if (raiders.length === 1 || onMap === 0) return 'raider:0'
    return onMap === raiders.length ? 'raider' : 'raider-or-hiding'
  },
  askedInstead({ public: { phase } }) {
    if (phase.type === 'setup_settlement') return phase.round === 1 ? 'first-wharf' : 'home'
    return phase.type === 'setup_road' && phase.round === 2 ? 'first-ship' : null
  },
  asSettlement: ['first-wharf', 'home'],
  setupRoad: text.firstRoad,
  places,
  text(piece) {
    const [name, of] = split(piece)
    if (name === 'crate') return text.load(of ? text.crateOf(of as Resource) : text.anyCrate)
    if (name === 'settlers' || name === 'crew') return text.load(text.name[name])
    if (name === 'raider') return of ? text.raider : text.anyRaider
    if (name === 'raider-or-hiding') return text.raiderOrHiding
    if (name === 'fever' || name === 'trouble' || name === 'nerevi' || name === 'tirrun')
      return text[name]
    if (name === 'landing') return text.landing
    if (name === 'founder') return text.founder
    if (name === 'sail') return text.sail
    if (name === 'scout') return text.scout
    if (name === 'scouts') return text.scouts
    if (name === 'fleet') return text.fleet
    if (name === 'first-wharf') return text.firstWharf
    if (name === 'home') return text.home
    return name === 'wharf' ? text.wharf : text.ship
  },
  Ghost,
}
