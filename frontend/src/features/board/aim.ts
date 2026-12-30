import type { Corner, Edge, Hex } from '@/lib/engine/contract'
import { HEX_OUTLINE, placeKey, type Layout, type Point } from './geometry'

/** A place the player may choose now, and what goes there. */
export type BoardTarget =
  | { at: 'corner'; id: Corner; as: 'settlement' | 'city' }
  | { at: 'edge'; id: Edge; as: 'road' }
  | { at: 'hex'; id: Hex; as: 'robber' }

/** The smallest area a finger can choose with confidence, in CSS pixels. */
export const TOUCH = 44

export const sameTarget = (a: BoardTarget | null, b: BoardTarget | null) =>
  a === b || (a !== null && b !== null && placeKey(a) === placeKey(b))

/** How far a point is from a target, in W. A hex counts from its centre to its sides, at 0.5. */
function distance(island: Layout, { at, id }: BoardTarget, { x, y }: Point): number {
  const { edgeEnds, hexCentres, placePoint } = island
  if (at === 'corner') {
    const corner = placePoint({ at, id })
    return Math.hypot(x - corner.x, y - corner.y)
  }
  if (at === 'edge') {
    // To the middle half of the edge: its ends belong to the corners.
    const [a, b] = edgeEnds[id]
    const along = { x: b.x - a.x, y: b.y - a.y }
    const share = ((x - a.x) * along.x + (y - a.y) * along.y) / (along.x ** 2 + along.y ** 2)
    const near = Math.min(0.75, Math.max(0.25, share))
    return Math.hypot(x - a.x - near * along.x, y - a.y - near * along.y)
  }
  const dx = x - hexCentres[id].x
  // The slant flattens the hexagons: this makes them regular again.
  const dy = ((y - hexCentres[id].y) / Math.abs(HEX_OUTLINE[0].y)) * 0.5
  return Math.max(Math.abs(dx), Math.abs(dx / 2 + dy), Math.abs(dx / 2 - dy))
}

/** The offered target nearest to a point of the board, if the point is on or beside one. */
export function aimAt(
  island: Layout,
  targets: readonly BoardTarget[],
  point: Point,
  w: number
): BoardTarget | null {
  let nearest: BoardTarget | null = null
  let least = Infinity
  for (const target of targets) {
    const reach = target.at === 'hex' ? 0.5 : Math.max(0.24, TOUCH / 2 / w)
    const away = distance(island, target, point)
    if (away <= reach && away < least) {
      nearest = target
      least = away
    }
  }
  return nearest
}

/** The width of a hexagon at which no other target for the same piece is within a finger. */
export function clearWidth(
  { placePoint }: Layout,
  targets: readonly BoardTarget[],
  target: BoardTarget
): number {
  const here = placePoint(target)
  const gaps = targets
    .filter(other => other.as === target.as && !sameTarget(other, target))
    .map(placePoint)
    .map(({ x, y }) => Math.hypot(x - here.x, y - here.y))
  return TOUCH / Math.min(...gaps, Infinity)
}
