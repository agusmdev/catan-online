/**
 * Places on the 3D table, in the measures of docs/ART3D.md: the unit is the side of a hexagon, X goes
 * right, Y up and Z towards the player. The places themselves come from the flat board, whose points
 * are in W with the slant of the painting: `toWorld` takes the slant away.
 */
import type { Board, Edge, Hex, Port } from '@/lib/engine/contract'
import { BOARD_ART } from '@/lib/art'
import { layoutOf, type Layout, type Place, type Point } from '@/features/board/geometry'

export interface Spot {
  x: number
  z: number
}

/** Width of a hexagon. */
export const HEX_WIDTH = Math.sqrt(3)
/** One half side of a hexagon is this much of the flat board. */
const FLAT_HALF_SIDE = BOARD_ART.grid.step[1]

export const toWorld = ({ x, y }: Point): Spot => ({
  x: x * HEX_WIDTH,
  z: (y / FLAT_HALF_SIDE) * 0.5,
})
export const toFlat = ({ x, z }: Spot): Point => ({
  x: x / HEX_WIDTH,
  y: z * 2 * FLAT_HALF_SIDE,
})

/** Where the robber stands on a hex: beside its number. */
const ROBBER_X = -0.42
/** A harbour lies in the near half of its sea hexagon: straight out from the middle of the edge. */
const HARBOUR_OUT = HEX_WIDTH / 4

function world(island: Layout) {
  const { map, placePoint } = island
  const hexSpots = island.hexCentres.map(toWorld)
  const cornerSpots = island.cornerPoints.map(toWorld)
  const edgeSpots = island.edgeEnds.map(([a, b]) => {
    const from = toWorld(a)
    const to = toWorld(b)
    return {
      x: (from.x + to.x) / 2,
      z: (from.z + to.z) / 2,
      /** Turn around Y that lays the X axis along the edge. */
      turn: -Math.atan2(to.z - from.z, to.x - from.x),
      ends: [from, to] as const,
    }
  })
  /** From the land to the middle of a coast edge, one unit long. */
  const outward = (edge: Edge): Spot => {
    const middle = edgeSpots[edge]
    const land = hexSpots[map.edges[edge].hexes[0]]
    const away = Math.hypot(middle.x - land.x, middle.z - land.z)
    return { x: (middle.x - land.x) / away, z: (middle.z - land.z) / away }
  }
  const harbourSpot = (edge: Edge): Spot => {
    const out = outward(edge)
    return {
      x: edgeSpots[edge].x + out.x * HARBOUR_OUT,
      z: edgeSpots[edge].z + out.z * HARBOUR_OUT,
    }
  }
  return {
    map,
    hexSpots,
    cornerSpots,
    edgeSpots,
    harbourSpot,
    robberSpot: (hex: Hex): Spot => ({ x: hexSpots[hex].x + ROBBER_X, z: hexSpots[hex].z }),
    /** Turn around Y of a harbour: its +Z looks out to sea, so its two gangways end at the corners of the edge. */
    harbourTurn(edge: Edge): number {
      const out = outward(edge)
      return Math.atan2(out.x, out.z)
    },
    /** Which way, and how far, a sail moves for each time that it grows by its own size. */
    sailOut(edge: Edge): Spot {
      const out = outward(edge)
      // On the near coast it stands before its corners, so it has farther to go.
      const far = out.z > 0.1 ? 0.5 : 0.2
      return { x: out.x * far, z: out.z * far }
    },
    placeSpot: (place: Place): Spot =>
      place.at === 'port' ? harbourSpot(place.id) : toWorld(placePoint(place)),
  }
}
export type World = ReturnType<typeof world>

const WORLDS = new WeakMap<Layout, World>()
/** The places of the island of a game. */
export function worldOf(board: Pick<Board, 'hexes'>): World {
  const island = layoutOf(board)
  const known = WORLDS.get(island) ?? world(island)
  WORLDS.set(island, known)
  return known
}

/**
 * The sail of a harbour's ship (`port_sign`), which says what the harbour takes. It hangs on the mast,
 * always towards the player. Where the island is small on the screen the sail grows, and moves out to
 * sea as it does, so that it never covers a corner, a road or a number.
 */
export const SAIL = {
  /** Room for the writing, and how far it is in front of the origin of the sail. */
  width: 0.5,
  height: 0.28,
  front: 0.066,
  /** Its middle, from the place of the harbour. */
  up: 0.5,
  ahead: 0.15,
  grows: 2,
}

/** Height at which a piece on this place is seen and pointed at. */
export const placeHeight = ({ at }: Place) => (at === 'corner' ? 0.14 : at === 'edge' ? 0.06 : 0)

export const harbourNode = (port: Port) =>
  port.type === 'any' ? 'port_any' : `port_${port.resource}`

/** Corners of a hexagon with this side around its centre. The first one is the far one. */
export const hexagon = (side: number): Spot[] =>
  Array.from({ length: 6 }, (_, i) => ({
    x: Math.sin((i * Math.PI) / 3) * side,
    z: -Math.cos((i * Math.PI) / 3) * side,
  }))

type Solid = Spot & { y: number }

/** The points of the box round each harbour with its sail. */
const harbourBoxes = (board: Board): Solid[][] => {
  const { harbourSpot, sailOut } = worldOf(board)
  return board.ports.map(({ edge }) => {
    const ship = harbourSpot(edge)
    const out = sailOut(edge)
    const x = ship.x + out.x
    const z = ship.z + out.z
    return [
      { x: x - 0.58, y: 0.4, z },
      { x: x + 0.58, y: 0.4, z },
      { x, y: 0, z: z + 0.36 },
      { x, y: 0.9, z },
    ]
  })
}

/** Points that have to be on screen to see the whole island with its harbours. */
export const islandOutline = (board: Board): Solid[] => [
  ...worldOf(board).cornerSpots.map(spot => ({ ...spot, y: 0 })),
  ...harbourBoxes(board).flat(),
]

/** What nothing may cover while all of the island is in view: its corners, numbers and harbours. */
export function islandParts(board: Board): Solid[][] {
  const { cornerSpots, hexSpots } = worldOf(board)
  const around = ({ x, z }: Spot, half: number) => [
    { x: x - half, y: 0, z: z - half },
    { x: x + half, y: 0, z: z + half },
  ]
  return [
    ...cornerSpots.map(spot => around(spot, 0.2)),
    ...hexSpots.map(spot => around(spot, 0.3)),
    ...harbourBoxes(board),
  ]
}
