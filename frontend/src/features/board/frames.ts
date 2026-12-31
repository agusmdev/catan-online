/**
 * The geometry of a frame from the hexes in each of its rows: the same numbers as `geometry` in
 * contracts/board.py, which the rules engine uses. The two boards of the base game come ready in
 * BOARD, so only expansions need this. e2e/expansions.spec.ts compares both.
 */
import type { Board, BoardCorner, BoardEdge, BoardHex } from '@/lib/engine/contract'

export interface FrameMap {
  hexes: BoardHex[]
  corners: BoardCorner[]
  edges: BoardEdge[]
}

/** From the centre of a hex, clockwise from the top corner. */
const CORNERS = [
  [0, -2],
  [1, -1],
  [1, 1],
  [0, 2],
  [-1, 1],
  [-1, -1],
]
const ascending = (a: number, b: number) => a - b

export function geometryOf(rows: readonly number[]): FrameMap {
  const widest = Math.max(...rows)
  const centres = rows.flatMap((count, row) =>
    Array.from({ length: count }, (_, column) => [widest + 1 - count + 2 * column, 2 + 3 * row])
  )
  const pointsOf = ([x, y]: number[]) => CORNERS.map(([dx, dy]) => [x + dx, y + dy])
  const points = [
    ...new Map(centres.flatMap(pointsOf).map(point => [point.join(), point])).values(),
  ].sort(([ax, ay], [bx, by]) => ay - by || ax - bx)
  const cornerAt = new Map(points.map((point, corner) => [point.join(), corner]))
  const hexCorners = centres.map(centre =>
    pointsOf(centre).map(point => cornerAt.get(point.join())!)
  )
  const sidesOf = (corners: number[]) =>
    corners.map((corner, i) => [corner, corners[(i + 1) % 6]].sort(ascending))
  const ends = [
    ...new Map(hexCorners.flatMap(sidesOf).map(side => [side.join(), side])).values(),
  ].sort(([a, b], [c, d]) => a - c || b - d)
  const edgeAt = new Map(ends.map((side, edge) => [side.join(), edge]))
  const hexEdges = hexCorners.map(corners => sidesOf(corners).map(side => edgeAt.get(side.join())!))

  const edgeHexes: number[][] = ends.map(() => [])
  hexEdges.forEach((edges, hex) => edges.forEach(edge => edgeHexes[edge].push(hex)))
  const cornerHexes: number[][] = points.map(() => [])
  hexCorners.forEach((corners, hex) => corners.forEach(corner => cornerHexes[corner].push(hex)))
  const cornerEdges: number[][] = points.map(() => [])
  ends.forEach((side, edge) => side.forEach(corner => cornerEdges[corner].push(edge)))

  return {
    hexes: centres.map(([x, y], hex) => ({
      hex,
      x,
      y,
      corners: hexCorners[hex],
      edges: hexEdges[hex],
      neighbours: hexEdges[hex].map(edge => edgeHexes[edge].find(other => other !== hex) ?? null),
    })),
    corners: points.map(([x, y], corner) => ({
      corner,
      x,
      y,
      hexes: cornerHexes[corner],
      edges: cornerEdges[corner],
      neighbours: cornerEdges[corner]
        .map(edge => ends[edge].find(end => end !== corner)!)
        .sort(ascending),
    })),
    edges: ends.map(([a, b], edge) => ({
      edge,
      corners: [a, b],
      hexes: edgeHexes[edge],
      neighbours: [...new Set([...cornerEdges[a], ...cornerEdges[b]])]
        .filter(other => other !== edge)
        .sort(ascending),
      coast: edgeHexes[edge].length === 1,
    })),
  }
}

/**
 * The same with only the land in the lists of each corner and edge, as on a board without sea hexes.
 * So a coast is where one hex is left, and out at sea there is none.
 */
export function withSea({ hexes, corners, edges }: FrameMap, content: Board['hexes']): FrameMap {
  const isLand = (hex: number) => content[hex].type !== 'sea'
  return {
    hexes,
    corners: corners.map(corner => ({ ...corner, hexes: corner.hexes.filter(isLand) })),
    edges: edges.map(edge => {
      const land = edge.hexes.filter(isLand)
      return { ...edge, hexes: land, coast: land.length === 1 }
    }),
  }
}
