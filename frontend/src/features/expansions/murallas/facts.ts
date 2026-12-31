/**
 * What the screens of Murallas read from a view. Nothing here decides a rule: what may be done comes
 * from the legal moves, and these numbers only say why, or what it costs.
 */
import { layoutOf } from '@/features/board/geometry'
import { mapResources } from '@/features/game/hand/resources'
import {
  BOARD,
  GOOD_VALUES,
  MURALLAS_CARD_VALUES,
  MURALLAS_QUARTER_VALUES,
  type CardKind,
  type Corner,
  type Good,
  type Hex,
  type MoveExpansion,
  type MurallasBanner,
  type MurallasCard,
  type MurallasMove,
  type MurallasQuarter,
  type MurallasView,
  type PublicView,
  type Resource,
  type ResourceCounts,
  type Seat,
} from '@/lib/engine/contract'
import type { CardParts, MoveOf } from '../parts'
import { RULES } from './rules'

export const QUARTERS = MURALLAS_QUARTER_VALUES
/** The good that pays each kind of quarter (contracts/murallas.md section 1). */
export const GOOD_OF: Record<MurallasQuarter, Good> = { works: 'tile', fair: 'ale', watch: 'steel' }
/** What a workshop makes each good from (R-SHOP-1). */
export const MADE_FROM: Record<Good, Resource> = { tile: 'brick', ale: 'wheat', steel: 'ore' }

/** Four edicts of each kind, in the order of the contract. */
export const kindOf = (card: MurallasCard): MurallasQuarter =>
  QUARTERS[Math.floor(MURALLAS_CARD_VALUES.indexOf(card) / 4)]

const cards = (some: Partial<Record<CardKind, number>>) => mapResources(kind => some[kind] ?? 0)

export const murallasOf = ({ expansion }: Pick<PublicView, 'expansion'>): MurallasView | null =>
  expansion?.type === 'murallas' ? expansion : null

export const isTurnOf = ({ phase }: PublicView, seat: Seat) =>
  phase.type === 'main' && phase.turn.active === seat

/** Then nothing comes any more. */
export const isOver = ({ phase }: PublicView) => phase.type === 'finished'

// ---- Cities ----

export interface City {
  corner: Corner
  seat: Seat
  isRuin: boolean
  hasWall: boolean
  /** Also those that are closed in a ruin. */
  quarters: MurallasQuarter[]
  landmark: MurallasQuarter | null
  isThriving: boolean
  /** Its workshop worked in this turn. */
  hasWorked: boolean
  /** The goods that its ground gives (R-SHOP-1). */
  goods: Good[]
  /** R-QUART-5. A ruin has none (R-RUIN-2). */
  splendour: number
}

export function groundOf({ board }: Pick<PublicView, 'board'>, corner: Corner): Hex[] {
  return layoutOf(board).map.corners[corner].hexes
}

function resourcesAt(view: PublicView, corner: Corner): Resource[] {
  return groundOf(view, corner).flatMap(hex => {
    const content = view.board.hexes[hex]
    return content.type === 'land' ? BOARD.terrain_resources[content.terrain] : []
  })
}

function cityAt(view: PublicView, all: MurallasView, corner: Corner, seat: Seat): City {
  const isRuin = all.ruins.includes(corner)
  const quarters = QUARTERS.filter(quarter => all.quarters[quarter].includes(corner))
  const landmark = QUARTERS.find(quarter => all.landmarks[quarter] === corner) ?? null
  const near = resourcesAt(view, corner)
  return {
    corner,
    seat,
    isRuin,
    hasWall: all.walls.includes(corner),
    quarters,
    landmark,
    isThriving: !isRuin && quarters.length === QUARTERS.length,
    hasWorked: all.turn.worked.includes(corner),
    goods: isRuin ? [] : GOOD_VALUES.filter(good => near.includes(MADE_FROM[good])),
    splendour: isRuin ? 0 : quarters.length + (landmark ? RULES.landmarkSplendour : 0),
  }
}

/** The cities of one player or of everybody, from the top of the board. */
export function citiesOf(view: PublicView, seat?: Seat): City[] {
  const all = murallasOf(view)
  if (!all) return []
  return view.buildings.flatMap((building, corner) =>
    building?.piece === 'city' && (seat === undefined || building.seat === seat)
      ? cityAt(view, all, corner, building.seat)
      : []
  )
}

export const hasQuarter = (view: PublicView, seat: Seat, quarter: MurallasQuarter) =>
  citiesOf(view, seat).some(city => !city.isRuin && city.quarters.includes(quarter))

export const thrivingOf = (view: PublicView, seat: Seat) =>
  citiesOf(view, seat).filter(({ isThriving }) => isThriving).length

// ---- Prices ----

export const makeCost = ({ quarters }: City, good: Good) =>
  cards({ [MADE_FROM[good]]: 1, ...(!quarters.includes('works') && { wood: 1 }) })

export const quarterCost = (view: PublicView, { quarters }: City, quarter: MurallasQuarter) =>
  cards(
    murallasOf(view)?.turn.masons
      ? {}
      : { [GOOD_OF[quarter]]: RULES.quarterCost[quarters.length] ?? 0 }
  )

export const landmarkCost = () =>
  mapResources(kind => (GOOD_VALUES.some(good => good === kind) ? RULES.landmarkCost : 0))

/** How much of its good an edict costs this player, or who has its quarter (R-EDICT-2). */
export function edictCost(view: PublicView, seat: Seat | null, card: MurallasCard): number {
  const isFree = RULES.freeEdicts.some(free => free === card)
  const isDearer = seat !== null && !hasQuarter(view, seat, kindOf(card))
  return (isFree ? 0 : RULES.edictCost) + (isDearer ? RULES.edictWithoutQuarter : 0)
}

export const costOf = (item: keyof typeof RULES.costs): ResourceCounts => cards(RULES.costs[item])
export const marchCost = (view: PublicView) =>
  murallasOf(view)?.turn.free_marches ? cards({}) : costOf('march')

// ---- Banners and the siege ----

export const bannersOf = (view: PublicView, seat: Seat): MurallasBanner[] =>
  murallasOf(view)?.banners.filter(banner => banner.seat === seat) ?? []

/** The rank of a new banner on this hex, or null without a building of the player there (R-BAN-2). */
export function startRank(view: PublicView, seat: Seat, hex: Hex): number | null {
  const { map } = layoutOf(view.board)
  if (!map.hexes[hex].corners.some(corner => view.buildings[corner]?.seat === seat)) return null
  const isWatched = citiesOf(view, seat).some(
    ({ corner, isRuin, quarters }) =>
      !isRuin && quarters.includes('watch') && groundOf(view, corner).includes(hex)
  )
  return isWatched ? 2 : 1
}

/** How far the raid goes at the start of a round (R-RAID-2). */
export const roundDays = ({ players }: Pick<PublicView, 'players'>) =>
  players.length < RULES.manyPlayers ? RULES.roundDays.few : RULES.roundDays.many

export interface Siege {
  city: City
  strength: number
  defence: number
  /** The part of the defence that is of the owner alone (R-RAID-6). */
  alone: number
  holds: boolean
  /** Who would take the laurel if the raid attacked now (R-RAID-6), or null when the city falls. */
  laurel: Seat | null
  /** What each player adds with their banners on the ground, from the owner clockwise. */
  shares: { seat: Seat; ranks: number }[]
  ground: Hex[]
}

/** The city that the raid has named, or null: also once the game is over, when nothing comes any more. */
export const namedOf = (view: PublicView) =>
  isOver(view) ? null : (murallasOf(view)?.raid.target ?? null)

/** The city that the raid has named, and what an attack would do now. */
export function siegeOf(view: PublicView): Siege | null {
  const all = murallasOf(view)
  const corner = namedOf(view)
  const owner = corner === null ? undefined : view.buildings[corner]?.seat
  if (!all || corner === null || owner === undefined) return null
  const city = cityAt(view, all, corner, owner)
  const ground = groundOf(view, corner)
  const count = view.players.length
  const shares = view.players.map((_, step) => {
    const seat = (owner + step) % count
    const ranks = all.banners
      .filter(banner => banner.seat === seat && ground.includes(banner.hex))
      .reduce((sum, { rank }) => sum + rank, 0)
    return { seat, ranks }
  })
  const { strength } = all.raid
  const defence = all.raid.defence ?? 0
  const holds = defence >= strength
  const alone =
    shares[0].ranks +
    (city.hasWall ? RULES.wallDefence : 0) +
    (city.quarters.includes('watch') ? RULES.watchDefence : 0)
  const others = shares.slice(1)
  const most = Math.max(...others.map(({ ranks }) => ranks))
  const saver = alone >= strength ? owner : others.find(({ ranks }) => ranks === most)?.seat
  return {
    city,
    strength,
    defence,
    alone,
    holds,
    laurel: holds ? (saver ?? null) : null,
    shares: shares.filter(({ ranks }) => ranks > 0),
    ground,
  }
}

export const isHome = ({ raid }: MurallasView) => raid.campaign > RULES.campaigns

// ---- Moves ----

export type OwnMove = MoveOf<'murallas'>
export const ownMoves = (moves: readonly MoveExpansion[] | undefined): OwnMove[] =>
  (moves ?? []).filter((move): move is OwnMove => move.move.type === 'murallas')

/** The moves of one kind, each with what it says. */
export const findMoves = <Type extends MurallasMove['type']>(
  moves: readonly OwnMove[],
  type: Type
) =>
  moves.flatMap(move => {
    const own = move.move.move
    return own.type === type ? [{ move, own: own as Extract<MurallasMove, { type: Type }> }] : []
  })

// ---- Cards ----

/** The rates that the ports of a player give (R-TRADE-9, R-TRADE-10). The rest comes from a fair. */
function portRates(view: PublicView, seat: Seat, kind: CardKind): number[] {
  const { map } = layoutOf(view.board)
  const ports = view.board.ports.filter(({ edge }) =>
    map.edges[edge].corners.some(corner => view.buildings[corner]?.seat === seat)
  )
  const rateOf = (port: (typeof ports)[number]) =>
    port.type === 'any' ? 3 : port.resource === kind ? 2 : 4
  return [4, ...ports.map(rateOf)]
}

export const cardParts = (rate: string): CardParts => ({
  goods: GOOD_VALUES,
  roadCost: view => (murallasOf(view)?.turn.road_crew ? cards({ wood: 1 }) : null),
  yieldOf: (view, corner) => (murallasOf(view)?.ruins.includes(corner) ? 1 : null),
  rateNote: (view, seat, kind, option) =>
    portRates(view, seat, kind).includes(option) ? null : rate,
  tradeGives: (view, kind) =>
    murallasOf(view)?.turn.market_day && view.supply[kind] === 'two_or_more' ? 2 : 1,
})
