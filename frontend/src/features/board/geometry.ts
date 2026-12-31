/**
 * From the contract's drawing coordinates to the painted board. The unit is W, the width of one
 * hexagon, as in assets/README.md; the origin is the middle of the island and y points down.
 * Which corner, edge and hex touch each other comes from BOARD: nothing here decides a rule.
 *
 * There are two islands, with numbers of their own: the small one, and the large one for 5 and 6
 * players (R-BIG-1). An expansion may have other frames, with sea in them. `layoutOf(board)` gives
 * the one of a game.
 */
import {
  BOARD,
  type Board,
  type Corner,
  type Edge,
  type Hex,
  type Port,
} from '@/lib/engine/contract'
import { BOARD_ART, sprite } from '@/lib/art'
import { geometryOf, withSea } from './frames'

export interface Point {
  x: number
  y: number
}

/** Anything on the board that has a place on screen. A port is named by its coast edge. */
export type Place =
  | { at: 'corner'; id: Corner }
  | { at: 'edge'; id: Edge }
  | { at: 'hex'; id: Hex }
  | { at: 'port'; id: Edge }

export const placeKey = ({ at, id }: Place) => `${at}-${id}`

const { origin, step } = BOARD_ART.grid
const between = (a: Point, b: Point): Point => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 })

/** The side of a hex that each item of its `edges` lies on. */
export const HEX_SIDES = ['ne', 'e', 'se', 'sw', 'w', 'nw'] as const

/** How a road runs on screen, as the sprites are named: v is |, up is /, down is \. */
type Run = 'v' | 'up' | 'down'
function runOf([a, b]: Point[]): Run {
  if (Math.abs(a.x - b.x) < 0.01) return 'v'
  return a.x < b.x === a.y > b.y ? 'up' : 'down'
}

/** What touches what on one island, from the contract. */
export type BoardMap = Pick<typeof BOARD, 'hexes' | 'corners' | 'edges'>

function layout(map: BoardMap, [originX, originY]: readonly number[]) {
  /** Contract units (half hex widths, half side lengths) to W. */
  const project = ({ x, y }: Point): Point => ({
    x: (x - originX) * step[0],
    y: (y - originY) * step[1],
  })
  const hexCentres = map.hexes.map(project)
  const cornerPoints = map.corners.map(project)
  /** Both ends of each edge. */
  const edgeEnds = map.edges.map(({ corners: [a, b] }) => [cornerPoints[a], cornerPoints[b]])
  const edgeMiddles = edgeEnds.map(([a, b]) => between(a, b))
  /** Which way each coast edge faces the sea. Inland edges have none. */
  const coastSide = (edge: Edge) =>
    HEX_SIDES[map.hexes[map.edges[edge].hexes[0]].edges.indexOf(edge)]
  /** Where the ship of a port lies: straight out to sea from the middle of its edge. */
  const shipPoint = (edge: Edge): Point => {
    const { x, y } = edgeMiddles[edge]
    const [dx, dy] = BOARD_ART.ports[coastSide(edge)].ship
    return { x: x + dx, y: y + dy }
  }
  return {
    map,
    hexCentres,
    cornerPoints,
    edgeEnds,
    edgeMiddles,
    edgeRuns: edgeEnds.map(runOf),
    coastSide,
    shipPoint,
    robberPoint: (hex: Hex): Point => ({
      x: hexCentres[hex].x + BOARD_ART.robber[0],
      y: hexCentres[hex].y + BOARD_ART.robber[1],
    }),
    placePoint({ at, id }: Place): Point {
      if (at === 'corner') return cornerPoints[id]
      if (at === 'edge') return edgeMiddles[id]
      if (at === 'hex') return hexCentres[id]
      return shipPoint(id)
    },
  }
}
export type Layout = ReturnType<typeof layout>

export const SMALL = layout(BOARD, origin)
export const LARGE = layout(BOARD.large, [6, 11])

/** By where the sea is, so that a new view of the same board has the same layout. */
const OTHERS = new Map<string, Layout>()

/** The island of a game, or its islands: they follow from the hexes. */
export function layoutOf({ hexes }: Pick<Board, 'hexes'>): Layout {
  if (hexes.length === BOARD.hexes.length) return SMALL
  if (hexes.length === BOARD.large.hexes.length) return LARGE
  const chart = hexes.map(({ type }) => (type === 'sea' || type === 'fog' ? '~' : '#')).join('')
  let found = OTHERS.get(chart)
  if (!found) {
    const rows = Object.values<number[]>({ ...BOARD.frames }).find(
      frame => frame.reduce((sum, count) => sum + count, 0) === hexes.length
    )
    if (!rows) throw new Error(`No frame has ${hexes.length} hexes`)
    const middle = [Math.max(...rows), 2 + (3 * (rows.length - 1)) / 2]
    found = layout(withSea(geometryOf(rows), hexes), middle)
    OTHERS.set(chart, found)
  }
  return found
}

/** Corners of a hex around its centre, clockwise from the top. The same on both islands. */
export const HEX_OUTLINE: Point[] = BOARD.hexes[0].corners.map(id => ({
  x: SMALL.cornerPoints[id].x - SMALL.hexCentres[0].x,
  y: SMALL.cornerPoints[id].y - SMALL.hexCentres[0].y,
}))
export const hexPath = (scale: number) =>
  `M${HEX_OUTLINE.map(({ x, y }) => `${(x * scale).toFixed(4)} ${(y * scale).toFixed(4)}`).join('L')}Z`

export interface Bounds {
  left: number
  top: number
  right: number
  bottom: number
}

export const shipSprite = (port: Port) =>
  `ports/ship-${port.type === 'any' ? 'any' : port.resource}` as const

/** What nothing may cover while all of the island is in view: its corners, numbers and harbours. */
export function islandParts(board: Board): Bounds[] {
  const { cornerPoints, hexCentres, shipPoint } = layoutOf(board)
  const around = ({ x, y }: Point, half: number): Bounds => ({
    left: x - half,
    top: y - half,
    right: x + half,
    bottom: y + half,
  })
  return [
    ...cornerPoints.map(point => around(point, 0.13)),
    ...hexCentres.map(point => around(point, 0.22)),
    ...board.ports.map(port => {
      const { x, y } = shipPoint(port.edge)
      const [left, top, right, bottom] = sprite(shipSprite(port), '1x').box
      return { left: x + left, top: y + top, right: x + right, bottom: y + bottom }
    }),
  ]
}

/** The island with its coast and the ports of this game, with a little air around them. */
export function islandBounds(board: Board): Bounds {
  const { cornerPoints, shipPoint } = layoutOf(board)
  // The painted coast goes this far beyond the outermost corners of the small island.
  const beyond = (axis: 'x' | 'y', side: 0 | 2, most: typeof Math.max) =>
    BOARD_ART.coast[axis === 'x' ? side : side + 1] - most(...SMALL.cornerPoints.map(p => p[axis]))
  const reach = (axis: 'x' | 'y', side: 0 | 2, most: typeof Math.max) =>
    most(...cornerPoints.map(point => point[axis])) + beyond(axis, side, most)
  const boxes = [
    [
      reach('x', 0, Math.min),
      reach('y', 0, Math.min),
      reach('x', 2, Math.max),
      reach('y', 2, Math.max),
    ],
    ...board.ports.map(port => {
      const { x, y } = shipPoint(port.edge)
      const [left, top, right, bottom] = sprite(shipSprite(port), '1x').box
      return [x + left, y + top, x + right, y + bottom]
    }),
  ]
  const { margin } = BOARD_ART.fit
  return {
    left: Math.min(...boxes.map(box => box[0])) - margin,
    top: Math.min(...boxes.map(box => box[1])) - margin,
    right: Math.max(...boxes.map(box => box[2])) + margin,
    bottom: Math.max(...boxes.map(box => box[3])) + margin,
  }
}
