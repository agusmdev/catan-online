/** Materials of the table that also move: planks, cloth, and land that answers. */
import { BufferAttribute, type BufferGeometry, type Material } from 'three'
import type { ResourceTerrain } from '@/lib/engine/contract'
import { sharedLike } from '../shared'
import moves from './moves.vertex.glsl?raw'
import rimPixels from './rim.fragment.glsl?raw'
import slicedPixels from './sliced.fragment.glsl?raw'

/** Seconds, for everything that waves. */
export const clock = { value: 0 }

type Move = 'SLICED' | 'WAVING' | 'HOPPING' | 'BENDING' | 'FLYING'

/** The same material, whose points also move as moves.vertex.glsl says. */
function moving(
  source: Material,
  move: Move,
  amount = { value: 1 },
  settings: Record<string, string> = {}
): Material {
  const material = source.clone()
  material.defines = { ...source.defines, [`MOVE_${move}`]: '', ...settings }
  material.onBeforeCompile = (shader, renderer) => {
    source.onBeforeCompile(shader, renderer)
    Object.assign(shader.uniforms, { uClock: clock, uAmount: amount })
    shader.vertexShader =
      moves +
      shader.vertexShader.replace(
        '#include <project_vertex>',
        'moveIt(transformed);\n#include <project_vertex>'
      )
    if (move === 'SLICED') {
      shader.fragmentShader =
        slicedPixels +
        shader.fragmentShader.replace('#include <clipping_planes_fragment>', 'dropOutside();')
    }
  }
  if (move === 'FLYING') {
    const { onBeforeCompile } = material
    material.onBeforeCompile = (shader, renderer) => {
      onBeforeCompile(shader, renderer)
      shader.fragmentShader =
        rimPixels +
        shader.fragmentShader.replace(
          '#include <opaque_fragment>',
          'outgoingLight = withRim(outgoingLight, normal, vViewPosition);\n#include <opaque_fragment>'
        )
    }
  }
  material.customProgramCacheKey = () => `${source.customProgramCacheKey()} ${move}`
  return material
}

function remember(make: (source: Material) => Material) {
  const known = new WeakMap<Material, Material>()
  return (source: Material) => {
    const old = known.get(source)
    if (old) return old
    const made = sharedLike(source, make(source))
    known.set(source, made)
    return made
  }
}

/** Shows only the part of a model between two places along its X axis: `cut` of the instance. */
export const sliced = remember(source => moving(source, 'SLICED'))

/** A good in the air, with warm light on its edge. */
export const flying = remember(source => moving(source, 'FLYING'))

/** Cloth in the wind. */
export const waving = remember(source => moving(source, 'WAVING'))

// ---- Land that answers ----

/** How far each land bends, how fast, and how close its waves are. */
const BEND: Partial<Record<ResourceTerrain, readonly [number, number, number]>> = {
  forest: [0.17, 7.5, 2.4],
  fields: [0.42, 9, 5.5],
  hills: [0.025, 14, 3],
}

export interface Answer {
  material: Material
  /** How much, from 0 to 1. */
  amount: { value: number }
}

/** A material of its own for each hex that answers at the same time. */
export function answering(source: Material, terrain: ResourceTerrain): Answer {
  const amount = { value: 0 }
  if (terrain === 'pasture') return { amount, material: moving(source, 'HOPPING', amount) }
  const bend = BEND[terrain]
  if (!bend) return { amount, material: source }
  const [BEND_FAR, BEND_FAST, BEND_CLOSE] = bend.map(value => value.toFixed(3))
  const settings = { BEND_FAR, BEND_FAST, BEND_CLOSE }
  return { amount, material: moving(source, 'BENDING', amount, settings) }
}

/**
 * Tells the animals from the land: things that stand apart, are small and low. Each gets a moment
 * of its own to jump, so that it jumps as a whole. x: when, from 0 to 1; y: whether it jumps.
 */
export function withHops(source: BufferGeometry): BufferGeometry {
  const points = source.getAttribute('position')
  const { index } = source
  const corners = index?.count ?? points.count
  const at = (corner: number) => (index ? index.getX(corner) : corner)
  const parent = Array.from({ length: points.count }, (_, i) => i)
  const root = (i: number): number => {
    while (parent[i] !== i) i = parent[i] = parent[parent[i]]
    return i
  }
  const same = new Map<string, number>()
  for (let i = 0; i < points.count; i++) {
    const place = [points.getX(i), points.getY(i), points.getZ(i)].map(v => Math.round(v * 2000))
    const first = same.get(place.join())
    if (first === undefined) same.set(place.join(), i)
    else parent[root(i)] = root(first)
  }
  for (let corner = 0; corner < corners; corner += 3) {
    parent[root(at(corner + 1))] = root(at(corner))
    parent[root(at(corner + 2))] = root(at(corner))
  }

  interface Box {
    x: [number, number]
    y: [number, number]
    z: [number, number]
    roots: number[]
  }
  const boxes = new Map<number, Box>()
  const widen = (range: [number, number], value: number) => {
    range[0] = Math.min(range[0], value)
    range[1] = Math.max(range[1], value)
  }
  for (let i = 0; i < points.count; i++) {
    const key = root(i)
    const empty = (): [number, number] => [Infinity, -Infinity]
    const box = boxes.get(key) ?? { x: empty(), y: empty(), z: empty(), roots: [key] }
    boxes.set(key, box)
    widen(box.x, points.getX(i))
    widen(box.y, points.getY(i))
    widen(box.z, points.getZ(i))
  }
  const size = ({ x, z }: Box) => Math.max(x[1] - x[0], z[1] - z[0])
  const SMALL = 0.3
  // Head, body and legs overlap: together they are one animal.
  const animals: Box[] = []
  for (const box of [...boxes.values()].sort((a, b) => size(b) - size(a))) {
    if (size(box) > SMALL || box.y[1] < 0.03) continue
    const home = animals.find(
      ({ x, z }) => box.x[0] <= x[1] && box.x[1] >= x[0] && box.z[0] <= z[1] && box.z[1] >= z[0]
    )
    if (!home) {
      animals.push({ ...box, x: [...box.x], y: [...box.y], z: [...box.z] })
      continue
    }
    for (const axis of ['x', 'y', 'z'] as const) box[axis].forEach(v => widen(home[axis], v))
    home.roots.push(...box.roots)
  }
  const hopOf = new Map<number, number>()
  animals
    .filter(box => size(box) <= SMALL && box.y[1] > 0.06 && box.y[1] < 0.24)
    .forEach(({ roots }, i) => roots.forEach(key => hopOf.set(key, (i * 0.37) % 1)))

  const hops = new Float32Array(points.count * 2)
  for (let i = 0; i < points.count; i++) {
    const when = hopOf.get(root(i))
    if (when !== undefined) hops.set([when, 1], i * 2)
  }
  const geometry = source.clone()
  geometry.setAttribute('hop', new BufferAttribute(hops, 2))
  return geometry
}

/** The highest places of a land, apart from each other: chimneys and peaks. */
export function peaksOf(geometry: BufferGeometry, amount: number) {
  const points = geometry.getAttribute('position')
  const all = Array.from({ length: points.count }, (_, i) => ({
    x: points.getX(i),
    y: points.getY(i),
    z: points.getZ(i),
  })).sort((a, b) => b.y - a.y)
  const peaks: typeof all = []
  for (const point of all) {
    if (peaks.length === amount) break
    if (peaks.every(({ x, z }) => Math.hypot(x - point.x, z - point.z) > 0.22)) peaks.push(point)
  }
  return peaks
}
