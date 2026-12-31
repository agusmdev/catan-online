/**
 * Where the pieces of Caravanas stand on the 3D table: docs/ART3D.md, "The pieces of Caravanas y
 * Fronteras". Numbers, robbers, harbours and corners stay free on both islands.
 */
import { worldOf, type Spot } from '@/features/board3d/world'
import type { Corner, Edge, Hex, PublicView } from '@/lib/engine/contract'
import { sideOf } from './things'

export interface Stand extends Spot {
  y?: number
  turn?: number
}
/** x, z and turn from the corner. On a road: `deck` says which one carries it. */
type Slot = readonly [x: number, z: number, turn?: number, deck?: 'front']

/** The top of a road. */
const DECK = 0.088
const ACROSS = Math.PI / 2
/** From the middle of a hexagon to its sides. */
const HALF = Math.sqrt(3) / 2

const from = ({ x, z }: Spot, [dx, dz]: readonly [number, number, ...unknown[]]): Spot => ({
  x: x + dx,
  z: z + dz,
})

const isOnLand = (view: PublicView, { x, z }: Spot) =>
  worldOf(view.board).hexSpots.some(hex => {
    const [dx, dz] = [Math.abs(x - hex.x), Math.abs(z - hex.z)]
    return Math.max(dx, dx / 2 + dz * HALF) <= HALF + 0.01
  })

/** Whether a road leaves this corner straight towards the player, or, without `front`, any road. */
function hasRoad(view: PublicView, corner: Corner, front: boolean) {
  const { map, cornerSpots } = worldOf(view.board)
  return map.corners[corner].edges.some(edge => {
    if (view.roads[edge] === null) return false
    const [a, b] = map.edges[edge].corners
    return !front || cornerSpots[a === corner ? b : a].z > cornerSpots[corner].z + 0.9
  })
}

/** The mill stands beside its building: on the left, where no robber comes near, if there is land. */
export function millStand(view: PublicView, corner: Corner): Stand {
  const spot = worldOf(view.board).cornerSpots[corner]
  const x = view.buildings[corner]?.piece === 'city' ? 0.42 : 0.36
  const z = sideOf(view, corner) === 'above' ? -0.05 : 0.1
  const left = from(spot, [-x, z])
  return isOnLand(view, left) ? left : from(spot, [x, z])
}

export function caravanStand(view: PublicView, corner: Corner): Stand {
  const spot = worldOf(view.board).cornerSpots[corner]
  const isFree = !view.buildings[corner]
  return {
    ...from(spot, [0, isFree ? 0 : 0.28]),
    y: hasRoad(view, corner, !isFree) ? DECK : 0,
  }
}

/** Beside a road, on the side of the player, and turned as the edge. */
export function riderStand(view: PublicView, edge: Edge): Stand {
  const { x, z, turn } = worldOf(view.board).edgeSpots[edge]
  const isUpright = Math.abs(Math.cos(turn)) < 0.01
  // Of an upright road the left side: on the right one is the place of the robber.
  const out = isUpright ? -Math.sign(Math.sin(turn)) : Math.sign(Math.cos(turn))
  const far = view.roads[edge] === null ? 0 : 0.13 * out
  return { x: x + Math.sin(turn) * far, z: z + Math.cos(turn) * far, turn }
}

const ON_TILE = {
  raiders: [
    [-0.25, 0.55],
    [0.02, 0.62],
  ],
  beacon: [0.38, 0.52],
} as const
export const raiderStands = (view: PublicView, hex: Hex, count: number): Stand[] =>
  ON_TILE.raiders.slice(0, count).map(place => from(worldOf(view.board).hexSpots[hex], place))
export const beaconStand = (view: PublicView, hex: Hex): Stand =>
  from(worldOf(view.board).hexSpots[hex], ON_TILE.beacon)

/** Beside what stands on a corner, best first. Up to six wagons may meet there. */
const SLOTS: Record<'above' | 'below', readonly Slot[]> = {
  above: [
    [0.44, 0.1],
    [-0.44, 0.1],
    [-0.42, -0.2],
    [0.42, -0.2],
    // The far side of the tile in front often hides these: they are the last ones.
    [0, 0.34],
    [0.33, 0.44],
  ],
  below: [
    [0.1, 0.33, ACROSS, 'front'],
    [-0.1, 0.33, ACROSS, 'front'],
    [0.42, 0.06],
    [-0.42, 0.06],
    [0.1, 0.66, ACROSS, 'front'],
    [-0.1, 0.66, ACROSS, 'front'],
  ],
}
const ALONE: Slot = [0, 0.29, 0, 'front']

/** The places of all wagons on one corner. */
export function wagonStands(
  view: PublicView,
  corner: Corner,
  count: number,
  isFree: boolean
): Stand[] {
  const spot = worldOf(view.board).cornerSpots[corner]
  const side = sideOf(view, corner)
  const beside = side === 'below' && count === 1 ? [ALONE] : SLOTS[side]
  const [land, sea] = [true, false].map(wanted =>
    beside.filter(slot => isOnLand(view, from(spot, slot)) === wanted)
  )
  const middle: Stand = { ...spot, y: hasRoad(view, corner, false) ? DECK : 0 }
  const deck = hasRoad(view, corner, true) ? DECK : 0
  const stands = [...land, ...sea].map(
    (slot): Stand => ({ ...from(spot, slot), turn: slot[2] ?? 0, y: slot[3] ? deck : 0 })
  )
  return (isFree ? [middle, ...stands] : stands).slice(0, count)
}
