/**
 * The board and the numbers of the rules, for the players and the referee of a full game. It reads
 * contracts/board.json and nothing of the app, so a mistake in the engine is not copied here.
 */
import { readFileSync } from 'node:fs'
import { t } from '../../../src/i18n/es'
import type { PublicView, Resource, ResourceCounts, Seat, SeatView } from '../../../src/types/play'

export interface BoardMap {
  hexes: { hex: number; y: number; corners: number[]; edges: number[] }[]
  corners: { corner: number; hexes: number[]; edges: number[]; neighbours: number[] }[]
  edges: { edge: number; corners: [number, number]; hexes: number[]; coast: boolean }[]
}
interface BoardFile extends BoardMap {
  /** For 5 and 6 players (R-BIG-1). */
  large: BoardMap
  terrain_resources: Record<string, Resource>
  costs: Record<'road' | 'settlement' | 'city' | 'development', ResourceCounts>
}

export const BOARD = JSON.parse(
  readFileSync(new URL('../../../../contracts/board.json', import.meta.url), 'utf8')
) as BoardFile
export const COSTS = BOARD.costs

/** The hexes, corners and edges of this game. */
export const mapOf = ({ board }: Pick<PublicView, 'board'>): BoardMap =>
  board.hexes.length === BOARD.large.hexes.length ? BOARD.large : BOARD

export const RESOURCES = ['wood', 'brick', 'wool', 'wheat', 'ore'] as const
/** The cards that an expansion adds to a hand. One without cards has no key (contracts/engine.schema.json). */
export const GOODS = ['tile', 'ale', 'steel'] as const
export type CardKind = keyof ResourceCounts
const KINDS: readonly CardKind[] = [...RESOURCES, ...GOODS]
/** The kinds of card in a game, in the order of every hand. */
export const kindsOf = (rules?: { goods?: unknown } | null) => (rules?.goods ? KINDS : RESOURCES)
export const countOf = (counts: ResourceCounts, kind: CardKind) => counts[kind] ?? 0
export const NONE: ResourceCounts = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }
export const cards = (part: Partial<ResourceCounts>): ResourceCounts => ({ ...NONE, ...part })
export const mapCards = (value: (resource: Resource) => number): ResourceCounts => ({
  wood: value('wood'),
  brick: value('brick'),
  wool: value('wool'),
  wheat: value('wheat'),
  ore: value('ore'),
})
export function mapKinds(value: (kind: CardKind) => number): ResourceCounts {
  const all = mapCards(value)
  for (const good of GOODS) if (value(good) !== 0) all[good] = value(good)
  return all
}
export const plus = (a: ResourceCounts, b: ResourceCounts, times = 1) =>
  mapKinds(kind => countOf(a, kind) + times * countOf(b, kind))
export const sum = (counts: object): number =>
  Object.values(counts).reduce((all: number, one: number) => all + one, 0)
export const covers = (hand: ResourceCounts, cost: ResourceCounts) =>
  KINDS.every(kind => countOf(hand, kind) >= countOf(cost, kind))
export const lacking = (hand: ResourceCounts, cost: ResourceCounts) =>
  mapCards(resource => Math.max(0, cost[resource] - hand[resource]))

const CORNER_SIDES = ['n', 'ne', 'se', 's', 'sw', 'nw'] as const
const EDGE_SIDES = ['ne', 'e', 'se', 'sw', 'w', 'nw'] as const

/** What a page calls a place, for who does not see the board. */
export function placeName(game: PublicView, at: 'hex' | 'corner' | 'edge', id: number): string {
  const { hexes, corners, edges } = mapOf(game)
  const hexName = (hex: number) => {
    const content = game.board.hexes[hex]
    return content.type === 'land'
      ? t.board.hex(content.terrain, content.number)
      : t.board.hex('desert')
  }
  const portName = (among: number[]) => {
    const port = game.board.ports.find(({ edge }) => among.includes(edge))
    return port && t.board.port(port.type === 'any' ? undefined : port.resource)
  }
  if (at === 'hex') return hexName(id)
  if (at === 'corner') {
    const { hexes: around, edges: ways } = corners[id]
    // Two corners of the coast may touch the same hex alone: the side tells them apart.
    const side = around.length === 1 ? CORNER_SIDES[hexes[around[0]].corners.indexOf(id)] : null
    const place = { hexes: around.map(hexName), sea: around.length < 3, side, port: portName(ways) }
    return t.board.corner(place)
  }
  const { hexes: around, coast } = edges[id]
  const side = coast ? EDGE_SIDES[hexes[around[0]].edges.indexOf(id)] : null
  return t.board.edge({ hexes: around.map(hexName), sea: coast, side, port: portName([id]) })
}

/** What a hex gives and with which number, or null for the desert. */
export function yieldOf({ board }: PublicView, hex: number) {
  const content = board.hexes[hex]
  if (content.type !== 'land') return null
  return { resource: BOARD.terrain_resources[content.terrain], number: content.number }
}

export const pips = (number: number) => 6 - Math.abs(7 - number)

export const otherEnd = (map: BoardMap, edge: number, corner: number) => {
  const [a, b] = map.edges[edge].corners
  return a === corner ? b : a
}

/** R-BLD-6: free, and no building one edge away. */
export const isOpen = (game: PublicView, corner: number) =>
  !game.buildings[corner] &&
  mapOf(game).corners[corner].neighbours.every(next => !game.buildings[next])

/** Where a settlement may go. In the placement rounds it needs no road (R-SET-3). */
export function settlementPlaces(game: PublicView, seat: Seat, isSetup: boolean): number[] {
  return mapOf(game)
    .corners.filter(
      ({ corner, edges }) =>
        isOpen(game, corner) && (isSetup || edges.some(edge => game.roads[edge] === seat))
    )
    .map(({ corner }) => corner)
}

/** R-BLD-3 and R-BLD-4 */
export function roadPlaces(game: PublicView, seat: Seat): number[] {
  const map = mapOf(game)
  return map.edges
    .filter(
      ({ edge, corners }) =>
        game.roads[edge] === null &&
        corners.some(corner => {
          const building = game.buildings[corner]
          if (building) return building.seat === seat
          return map.corners[corner].edges.some(next => game.roads[next] === seat)
        })
    )
    .map(({ edge }) => edge)
}

export const cityPlaces = ({ buildings }: PublicView, seat: Seat): number[] =>
  buildings.flatMap((building, corner) =>
    building?.seat === seat && building.piece === 'settlement' ? [corner] : []
  )

/** The places where the rules let this player put the piece they are asked for or want to buy. */
export function legalPlaces(
  { seat, public: game }: SeatView,
  piece: 'road' | 'settlement' | 'city' | 'robber'
): string[] {
  const { phase } = game
  const map = mapOf(game)
  if (piece === 'robber')
    return map.hexes.filter(({ hex }) => hex !== game.robber).map(({ hex }) => `hex-${hex}`)
  if (piece === 'city') return cityPlaces(game, seat).map(corner => `corner-${corner}`)
  if (piece === 'settlement')
    return settlementPlaces(game, seat, phase.type === 'setup_settlement').map(
      corner => `corner-${corner}`
    )
  const edges =
    phase.type === 'setup_road'
      ? map.corners[phase.settlement].edges.filter(edge => game.roads[edge] === null)
      : roadPlaces(game, seat)
  return edges.map(edge => `edge-${edge}`)
}

/** R-LONG-1 to R-LONG-3: the longest line of roads that uses none twice. */
export function routeLength(game: PublicView, seat: Seat): number {
  const { roads, buildings } = game
  const map = mapOf(game)
  const isCut = (corner: number) => {
    const building = buildings[corner]
    return !!building && building.seat !== seat
  }
  const used = new Set<number>()
  const from = (corner: number): number => {
    let best = 0
    for (const edge of map.corners[corner].edges) {
      if (roads[edge] !== seat || used.has(edge)) continue
      used.add(edge)
      const next = otherEnd(map, edge, corner)
      best = Math.max(best, 1 + (isCut(next) ? 0 : from(next)))
      used.delete(edge)
    }
    return best
  }
  return Math.max(...map.corners.map(({ corner }) => from(corner)))
}

/** The first road of the way to each corner within `most` roads where a settlement could go. */
export function waysToSettle(game: PublicView, seat: Seat, most: number) {
  const map = mapOf(game)
  const ways: { corner: number; first: number; roads: number }[] = []
  for (const first of roadPlaces(game, seat)) {
    const seen = new Set<number>()
    let front = map.edges[first].corners.filter(
      corner => !map.corners[corner].edges.some(edge => game.roads[edge] === seat)
    )
    for (let roads = 1; roads <= most && front.length > 0; roads++) {
      for (const corner of front) {
        seen.add(corner)
        if (isOpen(game, corner)) ways.push({ corner, first, roads })
      }
      front = front
        .filter(corner => !game.buildings[corner])
        .flatMap(corner =>
          map.corners[corner].edges
            .filter(edge => game.roads[edge] === null)
            .map(edge => otherEnd(map, edge, corner))
        )
        .filter(corner => !seen.has(corner))
    }
  }
  return ways
}
