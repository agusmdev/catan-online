/** Where Murallas puts things on a hex and around a city. The unit is the width of a hexagon. */
import { layoutOf, type Point } from '@/features/board/geometry'
import type { Corner, Hex, PublicView, Seat } from '@/lib/engine/contract'

/** The banner that marches is chosen: `march-from:12`. */
export const FROM = 'march-from:'

/**
 * Each player has the same place on every hex, at the sides of the number: two by two up to four
 * players, three by three on the large board. No two of them touch, also not across an edge.
 */
const FOUR = {
  width: 0.25,
  at: [-1, 1].flatMap(y => [-0.35, 0.35].map(x => ({ x, y: y * 0.165 }))),
}
const SIX = {
  width: 0.21,
  at: [-1, 0, 1].flatMap(y => [-0.34, 0.34].map(x => ({ x, y: y * 0.24 }))),
}

export function bannerPlace(view: PublicView, hex: Hex, seat: Seat): Point & { width: number } {
  const { width, at } = view.players.length > 4 ? SIX : FOUR
  const centre = layoutOf(view.board).hexCentres[hex]
  return { x: centre.x + at[seat].x, y: centre.y + at[seat].y, width }
}

/**
 * Over or under a corner, on the far end of its upright edge: no banner, no number and no building can
 * be there (R-BUILD-1). That edge goes up from the top of a hex, and down from its foot.
 */
export function besideCity(view: PublicView, corner: Corner): Point & { isAbove: boolean } {
  const { map, hexCentres, cornerPoints } = layoutOf(view.board)
  const { x, y } = cornerPoints[corner]
  const near = map.corners[corner].hexes.map(hex => hexCentres[hex])
  const own = near.find(centre => Math.abs(centre.x - x) < 0.01)
  const isAbove = own ? own.y > y : near.every(centre => centre.y < y)
  return { x, y: y + (isAbove ? -0.6 : 0.6), isAbove }
}
