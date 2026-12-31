import { t } from '@/i18n/es'
import type { Board, Edge, Hex } from '@/lib/engine/contract'
import { HEX_SIDES, layoutOf, type Place } from './geometry'

/** What the game calls each place, for screen readers and for tests: see i18n/es/board.ts. */

const CORNER_SIDES = ['n', 'ne', 'se', 's', 'sw', 'nw'] as const

function hexName(board: Board, hex: Hex): string {
  const content = board.hexes[hex]
  if (content.type === 'land') return t.board.hex(content.terrain, content.number)
  return t.board.hex(content.type, content.type === 'fair' ? content.number : undefined)
}

function portName(board: Board, edges: Edge[]): string | undefined {
  const port = board.ports.find(({ edge }) => edges.includes(edge))
  return port && t.board.port(port.type === 'any' ? undefined : port.resource)
}

/** Water has no name of its own, so out at sea the row and the place in it say which one it is. */
function waterName(board: Board, hex: Hex): string {
  const { hexes } = layoutOf(board).map
  const row = [...new Set(hexes.map(({ y }) => y))].indexOf(hexes[hex].y)
  const place = hexes.slice(0, hex).filter(({ y }) => y === hexes[hex].y).length
  return t.board.water(hexName(board, hex), row + 1, place + 1)
}

/** A corner or an edge with no land around it. */
function seaName(board: Board, { at, id }: Place): string {
  const { hexes } = layoutOf(board).map
  const around = hexes.filter(hex => (at === 'corner' ? hex.corners : hex.edges).includes(id))
  const [first] = around
  // At the end of the frame one hex may be all there is.
  const side =
    around.length > 1
      ? null
      : at === 'corner'
        ? CORNER_SIDES[first.corners.indexOf(id)]
        : HEX_SIDES[first.edges.indexOf(id)]
  const place = { hexes: around.map(({ hex }) => waterName(board, hex)), sea: false, side }
  return at === 'corner' ? t.board.corner(place) : t.board.edge(place)
}

export function placeName(board: Board, place: Place): string {
  const { at, id } = place
  const { map } = layoutOf(board)
  if (at === 'hex') return hexName(board, id)
  if (at === 'port') return portName(board, [id]) ?? ''
  if (at === 'corner') {
    const { hexes, edges } = map.corners[id]
    if (hexes.length === 0) return seaName(board, place)
    // The coast has two corners that touch only one and the same hex: the side tells them apart.
    const side = hexes.length === 1 ? CORNER_SIDES[map.hexes[hexes[0]].corners.indexOf(id)] : null
    return t.board.corner({
      hexes: hexes.map(hex => hexName(board, hex)),
      sea: hexes.length < 3,
      side,
      port: portName(board, edges),
    })
  }
  const { hexes, coast } = map.edges[id]
  if (hexes.length === 0) return seaName(board, place)
  return t.board.edge({
    hexes: hexes.map(hex => hexName(board, hex)),
    sea: coast,
    side: coast ? HEX_SIDES[map.hexes[hexes[0]].edges.indexOf(id)] : null,
    port: portName(board, [id]),
  })
}
