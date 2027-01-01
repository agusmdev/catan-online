import { voyagesHexName } from '@/features/expansions/voyages/hex-name'
import { t } from '@/i18n/es'
import { partsOf } from '@/features/expansions/registry'
import type { Board, Edge, Hex, PublicView } from '@/lib/engine/contract'
import { isExpansionPiece, pieceName, type BoardTarget } from './aim'
import { HEX_SIDES, layoutOf, type Place, type Point } from './geometry'

/** What the game calls each place, for screen readers and for tests: see i18n/es/board.ts. */

const CORNER_SIDES = ['n', 'ne', 'se', 's', 'sw', 'nw'] as const

/** Fairs have no number to tell them apart: from the top they are A, B, C. Null: it is the only one. */
export function letterOf({ hexes }: Board, hex: Hex): string | null {
  const fairs = hexes.flatMap(({ type }, id) => (type === 'fair' ? [id] : []))
  return fairs.length > 1 ? String.fromCharCode(65 + fairs.indexOf(hex)) : null
}

/** What the hex is, where its place in a row says which one. */
export function hexName(board: Board, hex: Hex): string {
  const content = board.hexes[hex]
  if (content.type === 'land') return t.board.hex(content.terrain, content.number)
  if (content.type === 'fair') return t.board.fair(letterOf(board, hex))
  if (content.type === 'desert' || content.type === 'sea' || content.type === 'fog')
    return t.board.hex(content.type)
  return voyagesHexName(content)
}

function portName(board: Board, edges: Edge[]): string | undefined {
  const port = board.ports.find(({ edge }) => edges.includes(edge))
  return port && t.board.port(port.type === 'any' ? undefined : port.resource)
}

/** Many hexes have this same name, and no number: only their place tells them apart. */
const isWild = (board: Board, hex: Hex) =>
  ['sea', 'fog', 'uncharted'].includes(board.hexes[hex].type)

const COMPASS = ['n', 'ne', 'e', 'se', 's', 'sw', 'w', 'nw'] as const

/** Out at sea, where a place of an expansion may touch no land: the nearest land, and the way from it. */
function fromLand(board: Board, corners: readonly number[]) {
  const { map } = layoutOf(board)
  // From the drawing units of the contract to true ones.
  const real = ({ x, y }: Point) => ({ x: (x * Math.sqrt(3)) / 2, y: y / 2 })
  const ends = corners.map(corner => real(map.corners[corner]))
  const mean = (axis: 'x' | 'y') => ends.reduce((sum, end) => sum + end[axis], 0) / ends.length
  const ways = map.hexes
    .filter(({ hex }) => !isWild(board, hex))
    .map(({ hex, x, y }) => {
      const centre = real({ x, y })
      return { hex, x: mean('x') - centre.x, y: mean('y') - centre.y }
    })
  const nearest = ways.reduce((a, b) => (Math.hypot(b.x, b.y) < Math.hypot(a.x, a.y) ? b : a))
  const eighth = Math.round(Math.atan2(nearest.x, -nearest.y) / (Math.PI / 4))
  return { land: hexName(board, nearest.hex), side: COMPASS[(eighth + 8) % 8] }
}

/** The row of a hex from the top, and its place there from the left. */
export function rowOf(board: Board, hex: Hex) {
  const { hexes } = layoutOf(board).map
  const { y } = hexes[hex]
  const row = hexes.filter(other => other.y === y)
  return {
    row: new Set(hexes.slice(0, hex + 1).map(other => other.y)).size,
    place: row.findIndex(other => other.hex === hex) + 1,
  }
}

/** A corner or an edge with no land beside it, by the first hex that it lies on. */
function outAtSea(board: Board, at: 'corners' | 'edges', id: number, ends: readonly number[]) {
  const { hexes } = layoutOf(board).map
  const { hex, [at]: around } = hexes.find(one => one[at].includes(id))!
  const sides = at === 'corners' ? CORNER_SIDES : HEX_SIDES
  return { ...fromLand(board, ends), where: rowOf(board, hex), at: sides[around.indexOf(id)] }
}

export function placeName(board: Board, { at, id }: Place): string {
  const { map } = layoutOf(board)
  if (at === 'hex') {
    const name = hexName(board, id)
    if (!isWild(board, id)) return name
    const where = rowOf(board, id)
    return t.board.hexAtSea(name, { ...fromLand(board, map.hexes[id].corners), where })
  }
  if (at === 'port') return portName(board, [id]) ?? ''
  if (at === 'corner') {
    const { hexes, edges } = map.corners[id]
    if (hexes.length === 0) return t.board.cornerAtSea(outAtSea(board, 'corners', id, [id]))
    // The coast has two corners that touch only one and the same hex: the side tells them apart.
    const side = hexes.length === 1 ? CORNER_SIDES[map.hexes[hexes[0]].corners.indexOf(id)] : null
    return t.board.corner({
      hexes: hexes.map(hex => hexName(board, hex)),
      sea: hexes.length < 3,
      side,
      port: portName(board, edges),
    })
  }
  const { hexes, coast, corners } = map.edges[id]
  if (hexes.length === 0) return t.board.edgeAtSea(outAtSea(board, 'edges', id, corners))
  return t.board.edge({
    hexes: hexes.map(hex => hexName(board, hex)),
    sea: coast,
    side: coast ? HEX_SIDES[map.hexes[hexes[0]].edges.indexOf(id)] : null,
    port: portName(board, [id]),
  })
}

/** The name of a place that the player may choose, with what tells it from others. */
export function targetName(board: Board, target: BoardTarget): string {
  const place = placeName(board, target)
  return 'name' in target && target.name ? `${target.name}. ${place}` : place
}

/** The name of the group of places for a piece. `expanded`: the view of a game with an expansion. */
export function placesLabel(expanded: PublicView | null, kind: BoardTarget['as']): string {
  if (!isExpansionPiece(kind)) return t.board.places(kind)
  if (!expanded?.expansion) return t.board.placesFor('')
  const { pieces } = partsOf(expanded.expansion)
  return t.board.placesFor(pieces?.text(pieceName(kind), expanded).ask ?? '')
}
