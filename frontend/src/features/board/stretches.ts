/** A player's roads as connected pieces, for whoever cannot see them. */
import type { Corner, Edge, PublicView, Seat } from '@/lib/engine/contract'
import { layoutOf } from './geometry'

export interface Stretch {
  /** In the order of a walk from one end. */
  edges: Edge[]
  /** Where it stops: no more own roads, or a rival's building. None when it closes a loop. */
  ends: Corner[]
}

/**
 * The longest first. A rival's building cuts a stretch, as it cuts a route (R-LONG-3). How long the
 * longest route is comes from the engine (`route_length`): a stretch may have branches.
 */
export function stretchesOf(
  { board, roads, buildings }: Pick<PublicView, 'board' | 'roads' | 'buildings'>,
  seat: Seat
): Stretch[] {
  const { map } = layoutOf(board)
  const isCut = (corner: Corner) => {
    const building = buildings[corner]
    return building !== null && building.seat !== seat
  }
  const ownAt = (corner: Corner) => map.corners[corner].edges.filter(edge => roads[edge] === seat)
  const isEnd = (corner: Corner) => isCut(corner) || ownAt(corner).length === 1
  const seen = new Set<Edge>()

  const walk = (edge: Edge): Edge[] => {
    if (seen.has(edge)) return []
    seen.add(edge)
    const onward = map.edges[edge].corners.filter(corner => !isCut(corner)).flatMap(ownAt)
    return [edge, ...onward.flatMap(walk)]
  }
  const own = roads.flatMap((owner, edge) => (owner === seat ? [edge] : []))
  const fromEnds = own.filter(edge => map.edges[edge].corners.some(isEnd))
  return [...fromEnds, ...own]
    .map(walk)
    .filter(edges => edges.length > 0)
    .map(edges => ({
      edges,
      ends: [...new Set(edges.flatMap(edge => map.edges[edge].corners.filter(isEnd)))],
    }))
    .sort((a, b) => b.edges.length - a.edges.length)
}
