/**
 * The numbers of hexes, corners and edges on a board of rows, by section 2 of contracts/rules.md:
 * hexes and corners row by row from the top, edges by their two corners. For a spec that prepares a
 * position on the board of an expansion.
 */
export interface Frame {
  hexes: { corners: number[]; edges: number[] }[]
  /** The two corners of each edge. */
  edges: number[][]
  /** Where they are, from the middle of the board: right and down, in sides of a hexagon. */
  spots: Record<'hexes' | 'corners', { x: number; z: number }[]>
  /** The row of each hex from the top and its place from the left, from 1. */
  places: { row: number; column: number }[]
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
  const centres = rows.flatMap((count, row) =>
    Array.from({ length: count }, (_, column) => [widest + 1 - count + 2 * column, 2 + 3 * row])
  )
  const all = centres.map(([x, y]) => AROUND.map(([dx, dy]) => [x + dx, y + dy]))
  const spotOf = ([x, y]: number[]) => ({
    x: ((x - widest) * Math.sqrt(3)) / 2,
    z: (y - (3 * rows.length + 1) / 2) / 2,
  })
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
    places: rows.flatMap((count, row) =>
      Array.from({ length: count }, (_, column) => ({ row: row + 1, column: column + 1 }))
    ),
    spots: {
      hexes: centres.map(spotOf),
      corners: [...corners.keys()].map(point => spotOf(point.split(',').map(Number))),
    },
  }
}
