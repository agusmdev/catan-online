import { TOUCH, type BoardTarget } from '@/features/board/aim'
import type { Point } from '@/features/board/geometry'
import type { TableCamera } from './camera'
import { placeHeight, type World } from './world'

/** Part of the width of a hexagon within which a corner or an edge is meant. */
const REACH = 0.24

/** How far a point of the screen is from a target, in CSS pixels, or Infinity if it means another. */
function distance(world: World, target: BoardTarget, at: Point, camera: TableCamera): number {
  const { edgeSpots, hexSpots, placeSpot } = world
  const height = placeHeight(target)
  if (target.at === 'hex') {
    const spot = camera.ground(at)
    const dx = Math.abs(spot.x - hexSpots[target.id].x)
    const dz = Math.abs(spot.z - hexSpots[target.id].z)
    // From the centre to its sides, which are half a width away.
    const away = Math.max(dx, dx / 2 + (dz * Math.sqrt(3)) / 2) / Math.sqrt(3)
    return away <= 0.5 ? away : Infinity
  }
  const middle = camera.toScreen(placeSpot(target), height)
  let away = Math.hypot(at.x - middle.x, at.y - middle.y)
  if (target.at === 'edge') {
    // To the middle half of the edge: its ends belong to the corners.
    const [a, b] = edgeSpots[target.id].ends.map(end => camera.toScreen(end, height))
    const along = { x: b.x - a.x, y: b.y - a.y }
    const share = ((at.x - a.x) * along.x + (at.y - a.y) * along.y) / (along.x ** 2 + along.y ** 2)
    const near = Math.min(0.75, Math.max(0.25, share))
    away = Math.hypot(at.x - a.x - near * along.x, at.y - a.y - near * along.y)
  }
  return away <= Math.max(REACH * middle.w, TOUCH / 2) ? away : Infinity
}

/** The offered target nearest to a point of the screen, if the point is on or beside one. */
export function aimOnScreen(
  world: World,
  targets: readonly BoardTarget[],
  at: Point,
  camera: TableCamera
): BoardTarget | null {
  let nearest: BoardTarget | null = null
  let least = Infinity
  for (const target of targets) {
    const away = distance(world, target, at, camera)
    if (away < least) {
      nearest = target
      least = away
    }
  }
  return nearest
}
