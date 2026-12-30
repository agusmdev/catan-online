/** Flat signs on the table: where a piece may go, and what is chosen. */
import { BufferGeometry, Path, RingGeometry, Shape, ShapeGeometry } from 'three'
import { shared } from './shared'

const lay = (geometry: BufferGeometry) => shared(geometry.rotateX(-Math.PI / 2))

/** A pill around a road, along X. */
function pill(length: number, radius: number, line: number): BufferGeometry {
  const trace = (path: Path, r: number) => {
    const half = length / 2
    path.moveTo(-half, -r)
    path.lineTo(half, -r)
    path.absarc(half, 0, r, -Math.PI / 2, Math.PI / 2, false)
    path.lineTo(-half, r)
    path.absarc(-half, 0, r, Math.PI / 2, Math.PI * 1.5, false)
  }
  const shape = new Shape()
  trace(shape, radius)
  const hole = new Path()
  trace(hole, radius - line)
  shape.holes.push(hole)
  return lay(new ShapeGeometry(shape, 12))
}

const ring = (radius: number, line: number, sides = 40) =>
  lay(new RingGeometry(radius - line, radius, sides))

/** Each mark is gold with a rim of ink under it, so that it shows on every terrain. */
export const MARKS = {
  corner: { gold: ring(0.27, 0.045), ink: ring(0.295, 0.095) },
  edge: { gold: pill(0.46, 0.14, 0.04), ink: pill(0.46, 0.165, 0.09) },
  hex: { gold: ring(0.78, 0.075, 6), ink: ring(0.82, 0.155, 6) },
  robber: { gold: ring(0.22, 0.045), ink: ring(0.245, 0.095) },
}
MARKS.hex.gold.rotateY(Math.PI / 6)
MARKS.hex.ink.rotateY(Math.PI / 6)
