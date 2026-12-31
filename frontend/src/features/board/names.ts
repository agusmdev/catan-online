import { voyagesHexName } from '@/features/expansions/voyages/hex-name'
import { t } from '@/i18n/es'
import type { Board, Edge, Hex } from '@/lib/engine/contract'
import { HEX_SIDES, layoutOf, type Place } from './geometry'

/** What the game calls each place, for screen readers and for tests: see i18n/es/board.ts. */

const CORNER_SIDES = ['n', 'ne', 'se', 's', 'sw', 'nw'] as const

function hexName(board: Board, hex: Hex): string {
  const content = board.hexes[hex]
  if (content.type === 'land') return t.board.hex(content.terrain, content.number)
  if (content.type === 'fair') return t.board.hex('fair', content.number)
  if (content.type === 'desert' || content.type === 'sea' || content.type === 'fog')
    return t.board.hex(content.type)
  return voyagesHexName(content)
}

function portName(board: Board, edges: Edge[]): string | undefined {
  const port = board.ports.find(({ edge }) => edges.includes(edge))
  return port && t.board.port(port.type === 'any' ? undefined : port.resource)
}

export function placeName(board: Board, { at, id }: Place): string {
  const { map } = layoutOf(board)
  if (at === 'hex') return hexName(board, id)
  if (at === 'port') return portName(board, [id]) ?? ''
  if (at === 'corner') {
    const { hexes, edges } = map.corners[id]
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
  return t.board.edge({
    hexes: hexes.map(hex => hexName(board, hex)),
    sea: coast,
    side: coast ? HEX_SIDES[map.hexes[hexes[0]].edges.indexOf(id)] : null,
    port: portName(board, [id]),
  })
}
