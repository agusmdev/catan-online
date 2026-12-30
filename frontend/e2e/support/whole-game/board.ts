/**
 * The board and the numbers of the rules, for the players and the referee of a full game. It reads
 * contracts/board.json and nothing of the app, so a mistake in the engine is not copied here.
 */
import { readFileSync } from 'node:fs'
import type { PublicView, Resource, ResourceCounts, Seat, SeatView } from '../../../src/types/play'

interface BoardFile {
  hexes: { hex: number; corners: number[]; edges: number[] }[]
  corners: { corner: number; hexes: number[]; edges: number[]; neighbours: number[] }[]
  edges: { edge: number; corners: [number, number]; hexes: number[]; coast: boolean }[]
  terrain_resources: Record<string, Resource>
  costs: Record<'road' | 'settlement' | 'city' | 'development', ResourceCounts>
}

export const BOARD = JSON.parse(
  readFileSync(new URL('../../../../contracts/board.json', import.meta.url), 'utf8')
) as BoardFile
export const COSTS = BOARD.costs

export const RESOURCES = ['wood', 'brick', 'wool', 'wheat', 'ore'] as const
export const NONE: ResourceCounts = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }
export const cards = (part: Partial<ResourceCounts>): ResourceCounts => ({ ...NONE, ...part })
export const mapCards = (value: (resource: Resource) => number): ResourceCounts => ({
  wood: value('wood'),
  brick: value('brick'),
  wool: value('wool'),
  wheat: value('wheat'),
  ore: value('ore'),
})
export const plus = (a: ResourceCounts, b: ResourceCounts, times = 1) =>
  mapCards(resource => a[resource] + times * b[resource])
export const sum = (counts: object): number =>
  Object.values(counts).reduce((all: number, one: number) => all + one, 0)
export const covers = (hand: ResourceCounts, cost: ResourceCounts) =>
  RESOURCES.every(resource => hand[resource] >= cost[resource])
export const lacking = (hand: ResourceCounts, cost: ResourceCounts) =>
  mapCards(resource => Math.max(0, cost[resource] - hand[resource]))

/** What a hex gives and with which number, or null for the desert. */
export function yieldOf({ board }: PublicView, hex: number) {
  const content = board.hexes[hex]
  if (content.type === 'desert') return null
  return { resource: BOARD.terrain_resources[content.terrain], number: content.number }
}

export const pips = (number: number) => 6 - Math.abs(7 - number)

const otherEnd = (edge: number, corner: number) => {
  const [a, b] = BOARD.edges[edge].corners
  return a === corner ? b : a
}

/** R-BLD-6: free, and no building one edge away. */
export const isOpen = ({ buildings }: PublicView, corner: number) =>
  !buildings[corner] && BOARD.corners[corner].neighbours.every(next => !buildings[next])

/** Where a settlement may go. In the placement rounds it needs no road (R-SET-3). */
export function settlementPlaces(game: PublicView, seat: Seat, isSetup: boolean): number[] {
  return BOARD.corners
    .filter(
      ({ corner, edges }) =>
        isOpen(game, corner) && (isSetup || edges.some(edge => game.roads[edge] === seat))
    )
    .map(({ corner }) => corner)
}

/** R-BLD-3 and R-BLD-4 */
export function roadPlaces(game: PublicView, seat: Seat): number[] {
  return BOARD.edges
    .filter(
      ({ edge, corners }) =>
        game.roads[edge] === null &&
        corners.some(corner => {
          const building = game.buildings[corner]
          if (building) return building.seat === seat
          return BOARD.corners[corner].edges.some(next => game.roads[next] === seat)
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
  if (piece === 'robber')
    return BOARD.hexes.filter(({ hex }) => hex !== game.robber).map(({ hex }) => `hex-${hex}`)
  if (piece === 'city') return cityPlaces(game, seat).map(corner => `corner-${corner}`)
  if (piece === 'settlement')
    return settlementPlaces(game, seat, phase.type === 'setup_settlement').map(
      corner => `corner-${corner}`
    )
  const edges =
    phase.type === 'setup_road'
      ? BOARD.corners[phase.settlement].edges.filter(edge => game.roads[edge] === null)
      : roadPlaces(game, seat)
  return edges.map(edge => `edge-${edge}`)
}

/** R-LONG-1 to R-LONG-3: the longest line of roads that uses none twice. */
export function routeLength({ roads, buildings }: PublicView, seat: Seat): number {
  const isCut = (corner: number) => {
    const building = buildings[corner]
    return !!building && building.seat !== seat
  }
  const used = new Set<number>()
  const from = (corner: number): number => {
    let best = 0
    for (const edge of BOARD.corners[corner].edges) {
      if (roads[edge] !== seat || used.has(edge)) continue
      used.add(edge)
      const next = otherEnd(edge, corner)
      best = Math.max(best, 1 + (isCut(next) ? 0 : from(next)))
      used.delete(edge)
    }
    return best
  }
  return Math.max(...BOARD.corners.map(({ corner }) => from(corner)))
}

/** The first road of the way to each corner within `most` roads where a settlement could go. */
export function waysToSettle(game: PublicView, seat: Seat, most: number) {
  const ways: { corner: number; first: number; roads: number }[] = []
  for (const first of roadPlaces(game, seat)) {
    const seen = new Set<number>()
    let front = BOARD.edges[first].corners.filter(
      corner => !BOARD.corners[corner].edges.some(edge => game.roads[edge] === seat)
    )
    for (let roads = 1; roads <= most && front.length > 0; roads++) {
      for (const corner of front) {
        seen.add(corner)
        if (isOpen(game, corner)) ways.push({ corner, first, roads })
      }
      front = front
        .filter(corner => !game.buildings[corner])
        .flatMap(corner =>
          BOARD.corners[corner].edges
            .filter(edge => game.roads[edge] === null)
            .map(edge => otherEnd(edge, corner))
        )
        .filter(corner => !seen.has(corner))
    }
  }
  return ways
}
