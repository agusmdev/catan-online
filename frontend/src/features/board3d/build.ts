/** Small tools to make shapes with a colour in every corner, so that all of them share one material. */
import {
  BoxGeometry,
  BufferAttribute,
  Color,
  ConeGeometry,
  CylinderGeometry,
  IcosahedronGeometry,
  type BufferGeometry,
} from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'

export interface Put {
  x?: number
  y?: number
  z?: number
  turn?: number
  /** Leans, in radians. */
  lean?: number
  scale?: number | readonly [number, number, number]
}

/** One colour, flat faces, and a place. */
export function shape(
  source: BufferGeometry,
  colour: string,
  { x = 0, y = 0, z = 0, turn = 0, lean = 0, scale = 1 }: Put = {}
): BufferGeometry {
  const geometry = source.index ? source.toNonIndexed() : source.clone()
  geometry.deleteAttribute('uv')
  if (typeof scale === 'number') geometry.scale(scale, scale, scale)
  else geometry.scale(...scale)
  geometry.rotateZ(lean).rotateY(turn).translate(x, y, z)
  geometry.computeVertexNormals()
  const { count } = geometry.attributes.position
  const { r, g, b } = new Color(colour)
  const colours = new Float32Array(count * 3)
  for (let i = 0; i < count; i++) colours.set([r, g, b], i * 3)
  geometry.setAttribute('color', new BufferAttribute(colours, 3))
  return geometry
}

export function merge(shapes: BufferGeometry[]): BufferGeometry {
  const whole = mergeGeometries(shapes)
  shapes.forEach(part => part.dispose())
  return whole
}

/** The basic forms stand on Y = 0. */
export const box = (w: number, h: number, d: number) =>
  new BoxGeometry(w, h, d).translate(0, h / 2, 0)
export const cone = (radius: number, h: number, sides: number) =>
  new ConeGeometry(radius, h, sides).translate(0, h / 2, 0)
export const pillar = (top: number, bottom: number, h: number, sides: number) =>
  new CylinderGeometry(top, bottom, h, sides).translate(0, h / 2, 0)
export const ball = (radius: number, detail = 0) => new IcosahedronGeometry(radius, detail)

/** The same numbers every time for the same seed. */
export function randomFrom(seed: number) {
  let state = seed * 2654435761
  return () => {
    state = (state + 0x6d2b79f5) | 0
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state)
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296
  }
}
