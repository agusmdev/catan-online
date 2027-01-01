/** The numbers of contracts/caravanas.md that the screen shows. The engine decides with its own. */
import type {
  CaravanasOrder,
  CaravanasScenario,
  CaravanasVariants,
  CaravanasView,
  CaravanasViewTable,
  Corner,
  Dice,
  Edge,
  Hex,
  PublicView,
  ResourceCounts,
} from '@/lib/engine/contract'
import { LARGE, layoutOf } from '@/features/board/geometry'
import { NO_RESOURCES } from '@/features/game/hand/resources'

/** The variants, in the order of the contract (CF-CFG-1). */
export const VARIANTS = [
  'chronicles',
  'truce',
  'harbour_guild',
] as const satisfies (keyof CaravanasVariants)[]

/** CF-CFG-1 and CF-CFG-3. */
const POINTS: Record<CaravanasScenario, number> = {
  open_road: 10,
  duel: 10,
  fair: 12,
  river_mills: 11,
  lanterns: 12,
  coast_fires: 12,
  workshops: 14,
}
export const pointsToWin = (scenario: CaravanasScenario, { harbour_guild }: CaravanasVariants) =>
  POINTS[scenario] + (harbour_guild ? 1 : 0)

/** CF-MILL-1, as edges: the arms one after the other. */
const RIVER: readonly Edge[] = [20, 28, 36, 45, 52, 59, 64, 40, 41, 42, 35]
const LARGE_RIVER: readonly Edge[] = [
  45, 54, 64, 73, 82, 89, 96, 101, 53, 42, 41, 40, 55, 47, 48, 49,
]
/** CF-SHOP-1: the corner of each workshop, by its number. */
const WORKSHOPS: readonly Corner[] = [13, 17, 19, 34, 36]
const LARGE_WORKSHOPS: readonly Corner[] = [12, 14, 34, 38, 60, 62]

/** CF-FAIR-4: the hexes of the fair, in its order. After the last comes the first. */
const RING: readonly Hex[] = [5, 4, 8, 13, 14, 10]
const LARGE_RING: readonly Hex[] = [4, 5, 10, 16, 21, 25, 24, 19, 13, 8]

const isLarge = (view: PublicView) => layoutOf(view.board) === LARGE
export const riverOf = (view: PublicView) => (isLarge(view) ? LARGE_RIVER : RIVER)
/** Where the fair goes when the next round starts (CF-FAIR-5). */
export function nextFairOf(view: PublicView, hex: Hex): Hex {
  const ring = isLarge(view) ? LARGE_RING : RING
  return ring[(ring.indexOf(hex) + 1) % ring.length]
}
export const workshopsOf = (view: PublicView) => (isLarge(view) ? LARGE_WORKSHOPS : WORKSHOPS)

const cost = (cards: Partial<ResourceCounts>): ResourceCounts => ({ ...NO_RESOURCES, ...cards })
export const COST = {
  bridge: cost({ wood: 1, brick: 1, ore: 1 }),
  mill: cost({ wood: 2, wheat: 1, ore: 1 }),
  rider: cost({ wool: 1, wheat: 1 }),
}
/** How many each player has (CF-MILL-3, CF-FIRE-4), and a wagon (CF-SHOP-6). */
export const MOST = { mills: 2, riders: 3, charters: 3, bid: 5, load: 2 }
/** CF-FAIR-6: the first, the second and the third. */
export const CHARTER_COINS = [14, 18, 22]
/** CF-FAIR-3. */
const DEALS = { usual: 3, atFair: 5 }
/** CF-SHOP-8 and CF-DUEL-5. */
export const PRICE = { cardCoins: 6, pavingCoins: 4, cardFavours: 2, settlersFavours: 1 }
/** The seat number of the free settlers, who are nobody (CF-DUEL-1). */
export const SETTLERS = 2

/** CF-LAN-8. */
export const lanternsForPoint = ({ players }: PublicView) => (players.length > 4 ? 2 : 3)

/** The part of Caravanas in a view, or null in any other game. */
export const caravanasOf = ({ expansion }: PublicView): CaravanasView | null =>
  expansion?.type === 'caravanas' ? expansion : null

type Table<Type extends CaravanasViewTable['type']> = Extract<CaravanasViewTable, { type: Type }>

/** What lies on the table if this scenario is played, or null. */
export function tableOf<Type extends CaravanasScenario>(
  view: PublicView,
  scenario: Type
): Table<Type> | null {
  const table = caravanasOf(view)?.table
  return table?.type === scenario ? (table as Table<Type>) : null
}

/** Deals that a player has left in this part of the turn (CF-FAIR-3). */
export function dealsLeft(view: PublicView, seat: number): number {
  const fair = tableOf(view, 'fair')
  if (!fair) return 0
  const { map } = layoutOf(view.board)
  const isThere = map.hexes[fair.hex].corners.some(corner => view.buildings[corner]?.seat === seat)
  return Math.max(0, (isThere ? DEALS.atFair : DEALS.usual) - fair.deals)
}

/** Resources with a 2:1 port of this player (CF-GUILD-1). Each resource has one port at most. */
export function portsOf({ board, buildings }: PublicView, seat: number): number {
  const { map } = layoutOf(board)
  const own = board.ports.flatMap(port =>
    port.type === 'resource' &&
    map.edges[port.edge].corners.some(corner => buildings[corner]?.seat === seat)
      ? [port.resource]
      : []
  )
  return new Set(own).size
}

/** Coins of an order: the edges on the shortest way between both workshops (CF-SHOP-2). */
export function payOf(view: PublicView, { origin, destination }: CaravanasOrder): number {
  const { corners } = layoutOf(view.board).map
  const shops = workshopsOf(view)
  let reached = new Set([shops[origin]])
  for (let steps = 0; steps < corners.length; steps++) {
    if (reached.has(shops[destination])) return steps
    reached = new Set([...reached, ...[...reached].flatMap(corner => corners[corner].neighbours)])
  }
  return 0
}

/** The workshops that a player has joined with a paved road of their own (CF-SHOP-9), by number. */
export function joinedBy(view: PublicView, seat: number): number[] {
  const paved = tableOf(view, 'workshops')?.paved ?? []
  const { edges } = layoutOf(view.board).map
  const reached = new Set(
    paved.flatMap(edge => (view.roads[edge] === seat ? edges[edge].corners : []))
  )
  return workshopsOf(view).flatMap((corner, id) => (reached.has(corner) ? [id] : []))
}

/** Whether a player trails (CF-GEN-1): nobody has fewer public points, and somebody has more. */
export function trails({ players }: PublicView, seat: number): boolean {
  const points = players.map(player => player.public_points)
  return points[seat] === Math.min(...points) && points[seat] < Math.max(...points)
}

/** The totals of this chapter. A 7 closed it: all cards are shuffled before the next (CF-CHR-2). */
export function chapterOf(drawn: readonly Dice[]): number[] {
  const totals = drawn.map(([a, b]) => a + b)
  return totals.at(-1) === 7 ? [] : totals
}
