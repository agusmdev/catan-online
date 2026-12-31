/**
 * The numbers of hexes, corners and edges on a board of rows, by section 2 of contracts/rules.md:
 * hexes and corners row by row from the top, edges by their two corners. For a spec that prepares a
 * position on the board of an expansion.
 */
export interface Frame {
  hexes: { corners: number[]; edges: number[] }[]
  /** The two corners of each edge. */
  edges: number[][]
}

/** From the centre of a hex, clockwise from the top. */
const AROUND = [
  [0, -2],
  [1, -1],
  [1, 1],
  [0, 2],
  [-1, 1],
  [-1, -1],
]

export function frameOf(rows: number[]): Frame {
  const widest = Math.max(...rows)
  const all = rows.flatMap((count, row) =>
    Array.from({ length: count }, (_, column) =>
      AROUND.map(([dx, dy]) => [widest + 1 - count + 2 * column + dx, 2 + 3 * row + dy])
    )
  )
  const numbered = (points: number[][], order: (a: number[], b: number[]) => number) =>
    new Map(
      [...new Map(points.map(point => [`${point}`, point])).values()]
        .sort(order)
        .map((point, id) => [`${point}`, id])
    )
  const corners = numbered(all.flat(), ([ax, ay], [bx, by]) => ay - by || ax - bx)
  const hexes = all.map(points => points.map(point => corners.get(`${point}`)!))
  const sides = hexes.map(own =>
    own.map((corner, i) => [corner, own[(i + 1) % 6]].sort((a, b) => a - b))
  )
  const edges = numbered(sides.flat(), ([a, b], [c, d]) => a - c || b - d)
  return {
    hexes: hexes.map((own, hex) => ({
      corners: own,
      edges: sides[hex].map(side => edges.get(`${side}`)!),
    })),
    edges: [...edges.keys()].map(side => side.split(',').map(Number)),
  }
}
