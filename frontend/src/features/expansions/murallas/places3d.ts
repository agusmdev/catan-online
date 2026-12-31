/**
 * Where the pieces of Murallas stand on the 3D table: assets/src3d/murallas/README.md. Numbers, roads,
 * robber, harbours and corners stay free on both islands.
 */
import type { Clearing } from '@/features/board3d/clearing'
import type { Models } from '@/features/board3d/models'
import { terrainNodes } from '@/features/board3d/terrain'
import { worldOf, type Spot } from '@/features/board3d/world'
import {
  MURALLAS_QUARTER_VALUES,
  type Board,
  type Corner,
  type Hex,
  type MurallasBanner,
  type MurallasQuarter,
  type PublicView,
  type Seat,
} from '@/lib/engine/contract'
import { citiesOf, murallasOf } from './facts'

export interface Stand extends Spot {
  y?: number
  turn?: number
  scale?: number
}

// ---- Places on a land ----

/** The sides of the number, in the order of the seats, as on the flat board: places.ts. */
const inRows = (x: number, rows: readonly number[], radius: number): Clearing[] =>
  rows.flatMap(z => [-x, x].map(side => ({ x: side, z, radius })))
const FOUR = { scale: 0.9, places: inRows(0.47, [-0.32, 0.32], 0.14) }
const SIX = { scale: 0.8, places: inRows(0.48, [-0.38, 0, 0.38], 0.12) }
/** A pennant flies to the right of its staff: a little to the left it keeps off the number on both sides. */
const PENNANT = -0.035

/**
 * Between the roads and the banners, from the corner of the city: in front of it where one land lies
 * there, and beside the road that leaves to the front where two do. The last one is seldom needed.
 */
const BEFORE: readonly Spot[] = [
  { x: 0, z: 0.41 },
  { x: -0.218, z: 0.3625 },
  { x: 0.218, z: 0.3625 },
]
const BESIDE: readonly Spot[] = [
  { x: -0.205, z: 0.37 },
  { x: 0.205, z: 0.37 },
  { x: -0.205, z: 0.65 },
  { x: 0.205, z: 0.65 },
  { x: -0.205, z: 0.92 },
]
/** Only in the water. */
const ASHORE: readonly Spot[] = [
  { x: -0.43, z: 0 },
  { x: 0.43, z: 0 },
  { x: 0, z: 0.72 },
]
const HALF = Math.sqrt(3) / 2
const FOOT = 0.1
const onLand = (spots: readonly Spot[], corner: Spot): Clearing[] =>
  spots.map(({ x, z }) => ({ x: x + corner.x, z: z + corner.z, radius: FOOT }))

export const CLEARINGS: readonly Clearing[] = [
  ...FOUR.places,
  ...SIX.places,
  ...onLand(BEFORE, { x: 0, z: -1 }),
  ...onLand(
    BESIDE.filter(({ x }) => x < 0),
    { x: HALF, z: -0.5 }
  ),
  ...onLand(
    BESIDE.filter(({ x }) => x > 0),
    { x: -HALF, z: -0.5 }
  ),
]

const apart = (a: Spot, b: Spot) => Math.hypot(a.x - b.x, a.z - b.z)

/** The ground of a land at one of its places. It is flat until its model is here. */
const heightAt = (models: Models, board: Board, hex: Hex, place: number) => {
  const node = terrainNodes(board)[hex]
  return (node && models.get(node)?.grounds?.[place]) || 0
}

// ---- Banners ----

const bannersFor = ({ players }: PublicView) => (players.length > 4 ? SIX : FOUR)
const placeOfSeat = (view: PublicView, seat: Seat) =>
  CLEARINGS.indexOf(bannersFor(view).places[seat])

/** On a peak it stands lower than the snow: higher up it would hide the land behind. */
const HIGHEST = 0.3

export function bannerStand(
  view: PublicView,
  models: Models,
  { hex, seat, rank }: MurallasBanner
): Stand {
  const { scale, places } = bannersFor(view)
  const { x, z } = worldOf(view.board).hexSpots[hex]
  const y = Math.min(HIGHEST, heightAt(models, view.board, hex, placeOfSeat(view, seat)))
  const aside = rank === 1 ? PENNANT * scale : 0
  return { x: x + places[seat].x + aside, y, z: z + places[seat].z, scale }
}

// ---- Quarters ----

interface QuarterSpot extends Spot {
  /** On land: which one, and its place there. */
  hex: Hex | null
  place: number
}
/** A ship lies here, or its gangways. */
const HARBOUR = 0.45

/** The three places at the foot of a city on this corner: on land first, then in the sea beside it. */
function footOf(board: Board, corner: Corner): QuarterSpot[] {
  const { map, cornerSpots, hexSpots, harbourSpot } = worldOf(board)
  const own = cornerSpots[corner]
  const { hexes, neighbours } = map.corners[corner]
  const goesFront = neighbours.some(other => {
    const { x, z } = cornerSpots[other]
    return Math.abs(x - own.x) > 0.1 && z > own.z
  })
  const hasFrontRoad = neighbours.some(other => cornerSpots[other].z > own.z + 0.9)
  const wanted = goesFront || !hasFrontRoad ? [...BEFORE, ...ASHORE] : BESIDE
  const spots = wanted.map(({ x, z }): QuarterSpot => {
    const spot = { x: own.x + x, z: own.z + z }
    for (const hex of hexes) {
      if (terrainNodes(board)[hex] === null) continue
      const place = CLEARINGS.findIndex(
        clearing =>
          clearing.radius === FOOT &&
          apart({ x: hexSpots[hex].x + clearing.x, z: hexSpots[hex].z + clearing.z }, spot) < 0.01
      )
      if (place >= 0) return { ...spot, hex, place }
    }
    return { ...spot, hex: null, place: -1 }
  })
  const isLand = ({ x, z }: Spot) =>
    hexSpots.some(hex => {
      const [dx, dz] = [Math.abs(x - hex.x), Math.abs(z - hex.z)]
      return Math.max(dx, dx / 2 + dz * HALF) < HALF
    })
  const sea = spots.filter(spot => spot.hex === null && !isLand(spot))
  const isFree = (spot: Spot) =>
    board.ports.every(({ edge }) => apart(harbourSpot(edge), spot) > HARBOUR)
  return [
    ...spots.filter(({ hex }) => hex !== null),
    ...sea.filter(isFree),
    ...sea.filter(spot => !isFree(spot)),
  ]
    .slice(0, MURALLAS_QUARTER_VALUES.length)
    .sort((a, b) => a.x - b.x || b.z - a.z)
}

/** By the island, which all views of a game share, and then by its harbours and the corner. */
const feet = new WeakMap<object, Map<string, QuarterSpot[]>>()
/** Fixed for each corner, whatever the city has: a quarter never moves when another one opens. */
function quarterSpot(board: Board, corner: Corner, quarter: MurallasQuarter): QuarterSpot {
  const island = worldOf(board)
  const known = feet.get(island) ?? new Map<string, QuarterSpot[]>()
  feet.set(island, known)
  const key = `${corner}:${board.ports.map(({ edge }) => edge).join()}`
  const foot = known.get(key) ?? footOf(board, corner)
  known.set(key, foot)
  return foot[MURALLAS_QUARTER_VALUES.indexOf(quarter)]
}

export function quarterStand(
  { board }: PublicView,
  models: Models,
  corner: Corner,
  quarter: MurallasQuarter
): Stand {
  const { x, z, hex, place } = quarterSpot(board, corner, quarter)
  return { x, z, y: hex === null ? 0 : heightAt(models, board, hex, place) }
}

/** The places of a land where something stands, or where the player has chosen to put a banner. */
export function clearedOf(view: PublicView, hex: Hex, chosen: Seat | null): number {
  let taken = chosen === null ? 0 : 1 << placeOfSeat(view, chosen)
  for (const banner of murallasOf(view)?.banners ?? []) {
    if (banner.hex === hex) taken |= 1 << placeOfSeat(view, banner.seat)
  }
  for (const { corner, quarters } of citiesOf(view)) {
    for (const quarter of quarters) {
      const spot = quarterSpot(view.board, corner, quarter)
      if (spot.hex === hex) taken |= 1 << spot.place
    }
  }
  return taken
}

// ---- The city ----

/** On the keep, between its teeth, or on the broken floor of a ruin. */
export function landmarkStand({ board }: PublicView, corner: Corner, isRuin: boolean): Stand {
  const { x, z } = worldOf(board).cornerSpots[corner]
  return { x, y: isRuin ? 0.15 : 0.47, z: z + 0.055 }
}

/** The top of a road, and the water. */
const DECK = 0.088
const WATER = -0.1

/**
 * The pennant of the raid stands at the far end of the upright road of the named city, where no
 * building can be (R-BUILD-1). On the coast there may be no such edge: then in the water, nearer.
 */
export function pennantStand(view: PublicView, corner: Corner): Stand {
  const { map, cornerSpots } = worldOf(view.board)
  const own = cornerSpots[corner]
  const end = map.corners[corner].neighbours.find(other => {
    return Math.abs(cornerSpots[other].x - own.x) < 0.1
  })
  if (end !== undefined) {
    const hasRoad = map.corners[end].edges.some(edge => view.roads[edge] !== null)
    return { ...cornerSpots[end], y: hasRoad ? DECK : 0 }
  }
  const isFar = map.corners[corner].hexes.every(hex => worldOf(view.board).hexSpots[hex].z > own.z)
  return { x: own.x, y: WATER, z: own.z + (isFar ? -0.62 : 0.72) }
}

// ---- The raid ----

const TURN = (-120 * Math.PI) / 180
const STEP = 0.72
const TRACK_TOP = 0.07
/** The left far side of the rim, on the island of up to 4 players and on that of 5 and 6. */
const TRACK = { small: { x: -4.183, z: -2.415 }, large: { x: -5.482, z: -3.165 } }
const RIM = 0.045

export function trackStand({ board }: PublicView): Stand {
  return { ...(board.hexes.length > 19 ? TRACK.large : TRACK.small), y: RIM, turn: TURN }
}

/** On the disc of a day, from the camp on day 0 to the gate on day 6. */
export function raidStand(view: PublicView, day: number): Stand {
  const { x, z } = trackStand(view)
  const along = (day - 3) * STEP
  return { x: x + Math.cos(TURN) * along, y: RIM + TRACK_TOP, z: z - Math.sin(TURN) * along }
}
