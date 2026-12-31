/**
 * What the screens of Murallas read from a view. Nothing here decides a rule: what may be done comes
 * from the legal moves, and these numbers only say why, or what it costs.
 */
import { layoutOf } from '@/features/board/geometry'
import { mapResources, withResource } from '@/features/game/hand/resources'
import {
  BOARD,
  MURALLAS_ACTION_CARD_VALUES,
  MURALLAS_BRANCH_VALUES,
  type CardKind,
  type Corner,
  type Good,
  type MurallasActionCard,
  type MurallasBanner,
  type MurallasBranch,
  type MurallasMove,
  type MurallasView,
  type MoveExpansion,
  type PublicView,
  type Resource,
  type ResourceCounts,
  type Seat,
  type SeatView,
} from '@/lib/engine/contract'
import type { CardParts, MoveOf } from '../parts'

export const BRANCHES = MURALLAS_BRANCH_VALUES
/** The good that pays each branch (contracts/murallas.md section 1). */
export const GOOD_OF: Record<MurallasBranch, Good> = { works: 'tile', fair: 'ale', watch: 'steel' }
/** R-BRANCH-2, R-BRANCH-3, R-MARK-1. */
export const LEVELS = { cost: [1, 2, 3, 5], ability: 2, landmark: 3, top: 4 } as const
/** R-MUR-4, R-RAID-1, R-RAID-5, R-DECK-3. */
export const MOST = { banners: 4, rank: 3, day: 6, laurels: 3, actions: 2 } as const

const cost = (cards: Partial<Record<CardKind, number>>) => mapResources(kind => cards[kind] ?? 0)
const COST = {
  wall: cost({ wood: 1, brick: 1, ore: 1 }),
  repair: cost({ brick: 1, wheat: 1, ore: 1 }),
  recruit: cost({ wood: 1, wool: 1 }),
  promote: cost({ wool: 1, ore: 1 }),
  rally: cost({ wheat: 1 }),
}

export const murallasOf = ({ expansion }: Pick<PublicView, 'expansion'>): MurallasView | null =>
  expansion?.type === 'murallas' ? expansion : null

/** The own action cards. A spectator has none. */
export const actionsOf = ({ own }: SeatView) =>
  own.expansion?.type === 'murallas' ? own.expansion.actions : null

/** The branch of an action card: five of each, in the order of the contract. */
export const branchOf = (card: MurallasActionCard): MurallasBranch =>
  BRANCHES[Math.floor(MURALLAS_ACTION_CARD_VALUES.indexOf(card) / 5)]

export const citiesOf = (view: PublicView, seat: Seat): Corner[] =>
  view.buildings.flatMap((building, corner) =>
    building?.seat === seat && building.piece === 'city' ? corner : []
  )
export const isRuin = (view: PublicView, corner: Corner) =>
  !!murallasOf(view)?.ruins.includes(corner)
export const hasWall = (view: PublicView, corner: Corner) =>
  !!murallasOf(view)?.walls.includes(corner)
export const standingOf = (view: PublicView, seat: Seat) =>
  citiesOf(view, seat).filter(corner => !isRuin(view, corner))
export const ruinsOf = (view: PublicView, seat: Seat) =>
  citiesOf(view, seat).filter(corner => isRuin(view, corner))
export const wallsOf = (view: PublicView, seat: Seat) =>
  citiesOf(view, seat).filter(corner => hasWall(view, corner)).length
export const bannersOf = (view: PublicView, seat: Seat): MurallasBanner[] =>
  murallasOf(view)?.banners.filter(banner => banner.seat === seat) ?? []

/** Ready, and it did nothing in this turn nor was it rallied in it (R-BAN-4). */
export const canAct = ({ phase }: PublicView, { seat, ready, today }: MurallasBanner) =>
  phase.type === 'main' && phase.turn.active === seat && ready && today === 'idle'

export const hasAbility = (view: PublicView, seat: Seat, branch: MurallasBranch) =>
  (murallasOf(view)?.levels[seat][branch] ?? 0) >= LEVELS.ability

/** Whether the next level of this player takes the landmark (R-MARK-1, R-MARK-2). */
export function takesLandmark(view: PublicView, seat: Seat, branch: MurallasBranch): boolean {
  const all = murallasOf(view)
  if (!all) return false
  const next = all.levels[seat][branch] + 1
  const holder = all.landmarks[branch]
  if (next > LEVELS.top || next < LEVELS.landmark) return false
  return holder === null || (holder.seat !== seat && next > all.levels[holder.seat][branch])
}

/** What a piece costs this player now: Andamios takes an ore away, Toque de alba pays for a banner. */
export function costNow(view: PublicView, seat: Seat, item: keyof typeof COST): ResourceCounts {
  const all = murallasOf(view)
  if (item === 'rally' && hasAbility(view, seat, 'watch') && !all?.turn.free_rally_used)
    return cost({})
  const cheaper = (item === 'wall' || item === 'repair') && hasAbility(view, seat, 'works')
  return cheaper ? withResource(COST[item], 'ore', -1) : COST[item]
}

export const levelCost = (branch: MurallasBranch, level: number) =>
  cost({ [GOOD_OF[branch]]: LEVELS.cost[level] ?? 0 })

export const defenceOf = ({ raid }: MurallasView) =>
  raid.shares.reduce((sum, share) => sum + share, 0)

/**
 * What the shares would mean if the raid attacked now: who has the most, and who would be sacked
 * (R-RAID-5 to R-RAID-7).
 */
export function outcomeOf(view: PublicView) {
  const all = murallasOf(view)
  if (!all) return null
  const { strength, shares } = all.raid
  const holds = defenceOf(all) >= strength
  const most = Math.max(...shares)
  const best = shares.flatMap((share, seat) => (share === most && most > 0 ? seat : []))
  const exposed = shares.flatMap((_, seat) => (standingOf(view, seat).length > 0 ? seat : []))
  const least = Math.min(...exposed.map(seat => shares[seat]))
  const isLaurel = best.length === 1 && all.laurels[best[0]] < MOST.laurels
  return {
    holds,
    best: holds ? best : [],
    isLaurel,
    sacked: holds ? [] : exposed.filter(seat => shares[seat] === least),
  }
}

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

const GOOD_FROM: Partial<Record<Resource, Good>> = { brick: 'tile', wheat: 'ale', ore: 'steel' }

/** The rates that the ports of a player give (R-TRADE-9, R-TRADE-10). The rest comes from Regateo. */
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
  goods: ['tile', 'ale', 'steel'],
  handLimit: (view, seat) => 7 + 2 * wallsOf(view, seat),
  costs: (view, seat) => ({
    ...(murallasOf(view)?.turn.road_crew && { road: cost({ wood: 1 }) }),
    ...(hasAbility(view, seat, 'works') && { city: withResource(BOARD.costs.city, 'ore', -1) }),
  }),
  yields(view, corner, resource) {
    const isStanding = view.buildings[corner]?.piece === 'city' && !isRuin(view, corner)
    return isStanding ? [resource, GOOD_FROM[resource] ?? resource] : [resource]
  },
  rateNote: (view, seat, kind, option) =>
    portRates(view, seat, kind).includes(option) ? null : rate,
  tradeGives: (view, kind) =>
    murallasOf(view)?.turn.market_day && view.supply[kind] === 'two_or_more' ? 2 : 1,
})
