/**
 * Trees, rocks and animals make way for what an expansion puts on a land. A part of the land that
 * stands apart, such as one tree, goes as a whole. Each land says with one number which of its places
 * are taken, so all lands of a kind stay one draw call.
 */
import { BufferAttribute, MeshDepthMaterial, type BufferGeometry, type Material } from 'three'
import { shared } from './shared'
import type { Spot } from './world'

/** A round place on a land, from its middle. */
export interface Clearing extends Spot {
  radius: number
}

/** Wider than this it is the ground itself, a terrace or a mountain: it stays. */
const GROUND = 0.55
/** Lower than this it is in nobody's way. */
const FLAT = 0.03
/** Steps along a side of a triangle: its corners alone would miss a roof over the place. */
const STEPS = 4

const vertex = `
#ifdef USE_INSTANCING
  if ((int(cleared + 0.5) & int(loose + 0.5)) != 0) transformed = vec3(0.0, -0.1, 0.0);
#endif`

function clears(material: Material) {
  const before = material.onBeforeCompile
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer)
    shader.vertexShader =
      'attribute float loose;\n#ifdef USE_INSTANCING\nattribute float cleared;\n#endif\n' +
      shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>${vertex}`)
  }
  const key = material.customProgramCacheKey()
  material.customProgramCacheKey = () => `${key} clearing`
}

const ready = new WeakSet<Material>()
/** The material of a land. All lands of a file share it. */
export function withClearings(material: Material): Material {
  if (!ready.has(material)) clears(material)
  ready.add(material)
  return material
}

let depth: MeshDepthMaterial | undefined
/** What makes way throws no shadow either. */
export function clearingDepth(): MeshDepthMaterial {
  if (!depth) {
    depth = shared(new MeshDepthMaterial())
    clears(depth)
  }
  return depth
}

/** Marks the parts of a land that stand on each place, and returns how high the ground is there. */
export function markClearings(geometry: BufferGeometry, places: readonly Clearing[]): number[] {
  const points = geometry.getAttribute('position')
  const corners = Array.from(geometry.index?.array ?? Array(points.count).keys())
  const parts = partsOf(geometry, corners)
  const masks = new Map<number, number>()
  const heights = places.map(() => 0)

  for (let corner = 0; corner < corners.length; corner += 3) {
    const [a, b, c] = [0, 1, 2].map(i => corners[corner + i])
    const part = parts.of(a)
    const [xs, ys, zs] = [a, b, c].reduce<[number[], number[], number[]]>(
      (all, i) => {
        all[0].push(points.getX(i))
        all[1].push(points.getY(i))
        all[2].push(points.getZ(i))
        return all
      },
      [[], [], []]
    )
    places.forEach(({ x, z, radius }, place) => {
      const isGround = parts.widthOf(part) > GROUND
      if (!isGround && ((masks.get(part) ?? 0) & (1 << place)) !== 0) return
      if (Math.max(...ys) <= FLAT) return
      if (Math.min(...xs) > x + radius || Math.max(...xs) < x - radius) return
      if (Math.min(...zs) > z + radius || Math.max(...zs) < z - radius) return
      // The ground under the middle of the thing, not at its edge: a slope reaches higher there.
      const reach = isGround ? radius * 0.35 : radius
      for (let i = 0; i <= STEPS; i++) {
        for (let j = 0; j <= STEPS - i; j++) {
          const [p, q] = [i / STEPS, j / STEPS]
          const at = (of: number[]) => of[0] * p + of[1] * q + of[2] * (1 - p - q)
          if (at(ys) <= FLAT || Math.hypot(at(xs) - x, at(zs) - z) > reach) continue
          if (isGround) heights[place] = Math.max(heights[place], at(ys))
          else masks.set(part, (masks.get(part) ?? 0) | (1 << place))
        }
      }
    })
  }
  const loose = new Float32Array(points.count)
  for (let i = 0; i < points.count; i++) loose[i] = masks.get(parts.of(i)) ?? 0
  geometry.setAttribute('loose', new BufferAttribute(loose, 1))
  return heights
}

/** Which points hang together. Points in the same place are one, though each face has its own. */
function partsOf(geometry: BufferGeometry, corners: readonly number[]) {
  const points = geometry.getAttribute('position')
  const parent = Array.from({ length: points.count }, (_, i) => i)
  const of = (i: number): number => {
    while (parent[i] !== i) i = parent[i] = parent[parent[i]]
    return i
  }
  const first = new Map<number, number>()
  const step = (value: number) => Math.round((value + 2) * 2000)
  for (let i = 0; i < points.count; i++) {
    const place = (step(points.getX(i)) * 8192 + step(points.getY(i))) * 8192 + step(points.getZ(i))
    const other = first.get(place)
    if (other === undefined) first.set(place, i)
    else parent[of(i)] = of(other)
  }
  for (let corner = 0; corner < corners.length; corner += 3) {
    parent[of(corners[corner + 1])] = of(corners[corner])
    parent[of(corners[corner + 2])] = of(corners[corner])
  }
  const boxes = new Map<number, [number, number, number, number]>()
  for (let i = 0; i < points.count; i++) {
    const [x, z] = [points.getX(i), points.getZ(i)]
    const box = boxes.get(of(i)) ?? [x, x, z, z]
    boxes.set(of(i), [
      Math.min(box[0], x),
      Math.max(box[1], x),
      Math.min(box[2], z),
      Math.max(box[3], z),
    ])
  }
  const widthOf = (part: number) => {
    const [left, right, far, near] = boxes.get(part) ?? [0, 0, 0, 0]
    return Math.max(right - left, near - far)
  }
  return { of, widthOf }
}
