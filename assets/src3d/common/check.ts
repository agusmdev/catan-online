/**
 * assets/pack3d --check: the finished files against docs/ART3D.md (numbers in contract.json).
 * It reads the files as the browser does, so it needs no Blender and no source.
 */
import { type Node, NodeIO, type Texture } from '@gltf-transform/core'
import { type EmissiveStrength, EXTMeshoptCompression, EXTTextureWebP, KHRMaterialsEmissiveStrength, KHRMeshQuantization } from '@gltf-transform/extensions'
import { MeshoptDecoder } from 'meshoptimizer'
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { basename, join, relative } from 'node:path'
import contract from './contract.json'

const ROOT = join(import.meta.dir, '../../..')
const SRC3D = join(ROOT, 'assets/src3d')
const FILES = join(ROOT, 'frontend/public/assets3d')
const { zones, tolerance: T } = contract
type Rule = (typeof contract.nodes)[number] & Record<string, never>
export const ruleOf = (node: string) =>
  contract.nodes.find(rule => new RegExp(`^(${rule.name})$`).test(node.replace(/_low$/, ''))) as Rule | undefined

const corners = [30, 90, 150, 210, 270, 330].map(a => [Math.cos((a * Math.PI) / 180), Math.sin((a * Math.PI) / 180)])
/** How far inside a hexagon of side `side`, standing on a point. */
const inside = (x: number, z: number, side: number) =>
  (side * Math.sqrt(3)) / 2 - Math.max(Math.abs(x), Math.abs(x) / 2 + (Math.abs(z) * Math.sqrt(3)) / 2)

/** How far a point lies outside the hexagon of side 1. Inside it is below 0. */
function outside(x: number, z: number) {
  const sides = [0, 60, 120, 180, 240, 300].map(a => [Math.cos((a * Math.PI) / 180), Math.sin((a * Math.PI) / 180)])
  const [out, along] = sides.map(([a, b]) => [x * a + z * b - Math.sqrt(3) / 2, z * a - x * b]).sort((p, q) => q[0] - p[0])[0]
  return Math.abs(along) <= 0.5 || out < 0 ? out : Math.hypot(out, Math.abs(along) - 0.5)
}

/** The highest a tile may be at a point, and the name of the place that says so. */
export function ceiling(x: number, z: number): [number, string] {
  if (Math.hypot(x, z) < zones.centre - T) return [zones.low, 'the circle of the number']
  if (corners.some(([a, b]) => Math.hypot(x - a, z - b) < zones.corner - T)) return [zones.low, 'a corner']
  if (inside(x, z, 1) < zones.side - T) return [zones.low, 'a side']
  if (Math.hypot(x - zones.robber[0], z - zones.robber[1]) < zones.robber[2] - T) return [zones.robberLow, 'the place of the robber']
  return [0.55, 'the tile']
}

export interface Shape {
  triangles: number
  min: number[]
  max: number[]
  radius: number
}

/** Triangles as the browser gets them, and what breaks the contract. */
export function measure(node: Node, rule: Rule | undefined): { shape: Shape; problems: string[] } {
  const problems: string[] = []
  const min = [Infinity, Infinity, Infinity]
  const max = [-Infinity, -Infinity, -Infinity]
  let triangles = 0
  let radius = 0
  const high = new Map<string, number>()
  const point = [0, 0, 0]
  const visit = (x: number, y: number, z: number) => {
    const [limit, place] = ceiling(x, z)
    if (y > limit + T && y > (high.get(place) ?? 0)) high.set(place, y)
  }
  const matrix = node.getWorldMatrix()
  if (matrix.some((v, i) => Math.abs(v - (i % 5 === 0 ? 1 : 0)) > 1e-6)) problems.push('the node is moved, turned or scaled: its origin must be the origin of the file')
  for (const prim of node.getMesh()?.listPrimitives() ?? []) {
    const position = prim.getAttribute('POSITION')!
    const index = prim.getIndices()!
    triangles += index.getCount() / 3
    const all = new Float32Array(position.getCount() * 3)
    for (let i = 0; i < position.getCount(); i++) {
      position.getElement(i, point)
      all.set(point, i * 3)
      for (let a = 0; a < 3; a++) {
        min[a] = Math.min(min[a], point[a])
        max[a] = Math.max(max[a], point[a])
      }
      radius = Math.max(radius, Math.hypot(point[0], point[2]))
    }
    if (!rule?.tile && !rule?.clear) continue
    // Corners alone would miss a roof that crosses a free place, so walk over each triangle.
    for (let i = 0; i < index.getCount(); i += 3) {
      const [a, b, c] = [0, 1, 2].map(k => index.getScalar(i + k) * 3)
      if (Math.max(all[a + 1], all[b + 1], all[c + 1]) <= zones.low) continue
      const long = Math.max(...[[a, b], [b, c], [c, a]].map(([p, q]) => Math.hypot(all[p] - all[q], all[p + 2] - all[q + 2])))
      const n = Math.min(24, Math.max(1, Math.ceil(long / 0.02)))
      for (let u = 0; u <= n; u++)
        for (let v = 0; v <= n - u; v++) {
          const [p, q, r] = [u / n, v / n, 1 - (u + v) / n]
          visit(p * all[a] + q * all[b] + r * all[c], p * all[a + 1] + q * all[b + 1] + r * all[c + 1], p * all[a + 2] + q * all[b + 2] + r * all[c + 2])
        }
    }
  }
  const n = (v: number) => v.toFixed(3)
  if (rule?.falls) problems.push(...fallsAway(node))
  for (const [place, y] of high) problems.push(`${n(y)} high in ${place}, where the limit is ${place === 'the tile' ? 0.55 : place.includes('robber') ? zones.robberLow : zones.low}`)
  if (!rule) return { shape: { triangles, min, max, radius }, problems: ['this name is not in docs/ART3D.md'] }
  const limit = node.getName().endsWith('_low') ? (rule.low ?? rule.triangles) : rule.triangles
  if (triangles > limit) problems.push(`${triangles} triangles, the limit is ${limit}`)
  if (rule.box) {
    const box = rule.box as number[]
    for (let a = 0; a < 3; a++) {
      if (max[a] - min[a] > box[a] + T) problems.push(`${n(max[a] - min[a])} along ${'XYZ'[a]}, the limit is ${box[a]}`)
      if (a !== 1 && Math.max(max[a], -min[a]) > box[a] / 2 + 0.02) problems.push(`it is not centred along ${'XYZ'[a]}: ${n(min[a])} to ${n(max[a])}`)
    }
  }
  if (rule.radius && radius > rule.radius + T) problems.push(`it leaves its circle: ${n(radius)}, the limit is ${rule.radius}`)
  if (rule.height && max[1] > rule.height + T) problems.push(`${n(max[1])} high, the limit is ${rule.height}`)
  if (rule.base !== undefined && Math.abs(min[1] - rule.base) > 0.01) problems.push(`its bottom is at Y = ${n(min[1])} and must be at ${rule.base}`)
  if (rule.tile) {
    if (Math.abs(min[1] + 0.14) > T) problems.push(`the body ends at Y = ${n(min[1])} and must end at -0.14`)
    if (Math.abs(max[2] - 0.97) > 0.012 || Math.abs(min[2] + 0.97) > 0.012 || max[0] - min[0] > 1.6801 + 2 * T) problems.push('it is not the hexagon of side 0.97 on its point')
  }
  return { shape: { triangles, min, max, radius }, problems }
}

/** Shores of neighbours overlap. They never share a plane if each only falls with the distance from its hexagon. */
function fallsAway(node: Node): string[] {
  const point = [0, 0, 0]
  const steps: [number, number][] = []
  for (const prim of node.getMesh()!.listPrimitives()) {
    const position = prim.getAttribute('POSITION')!
    for (let i = 0; i < position.getCount(); i++) {
      position.getElement(i, point)
      steps.push([outside(point[0], point[2]), point[1]])
    }
  }
  const problems: string[] = []
  steps.sort((a, b) => a[0] - b[0])
  const top = steps[0][1]
  for (const [i, [far, y]] of steps.entries()) {
    const before = steps.slice(0, i).findLast(([d]) => d < far - 0.05)
    if (before && y > before[1] - 0.002) problems.push(`it does not fall at ${far.toFixed(3)} from its hexagon: ${y.toFixed(4)} after ${before[1].toFixed(4)}`)
  }
  if (top > -0.01) problems.push(`it comes to Y = ${top.toFixed(3)}, too near the top of the tiles`)
  if (steps.some(([, y]) => y < -0.098)) problems.push('a part of it is under the water, which lies at -0.10')
  return problems.slice(0, 3)
}

export async function reader() {
  await MeshoptDecoder.ready
  return new NodeIO()
    .registerExtensions([EXTMeshoptCompression, EXTTextureWebP, KHRMaterialsEmissiveStrength, KHRMeshQuantization])
    .registerDependencies({ 'meshopt.decoder': MeshoptDecoder })
}

/** Every file under a folder. */
const walk = (folder: string): string[] =>
  existsSync(folder)
    ? readdirSync(folder, { withFileTypes: true }).flatMap(f =>
        ['.build', 'node_modules', '__pycache__'].includes(f.name) ? [] : f.isDirectory() ? walk(join(folder, f.name)) : [join(folder, f.name)],
      )
    : []

export async function check(only: string[] = []) {
  const io = await reader()
  const problems: string[] = []
  /** What one table downloads. No game loads every family: `tables` in contract.json says what each leaves out, and why one has a limit of its own. */
  const tables = Object.entries(contract.tables).map(([name, { without, ...own }]) => ({ name, without, limit: { ...contract.downloadKB, ...('high' in own && { high: own.high }) }, low: 0, high: 0 }))
  const add = (level: 'low' | 'high', kb: number, family?: string) => {
    for (const table of tables) if (!family || !table.without.includes(family)) table[level] += kb
  }
  const seen = new Map<string, string>()
  const together = new Map<string, number>()
  const files = existsSync(FILES) ? readdirSync(FILES).filter(f => f.endsWith('.glb')).sort() : []
  for (const file of files) {
    const low = file.endsWith('.low.glb')
    const family = file.replace(/(\.low)?\.glb$/, '')
    const say = (text: string) => problems.push(`${file}: ${text}`)
    const kb = statSync(join(FILES, file)).size / 1024
    const doc = await io.read(join(FILES, file))
    const root = doc.getRoot()
    const nodes = root.listNodes()
    const sample = nodes.every(n => ruleOf(n.getName())?.sample)
    if (!sample) add(low ? 'low' : 'high', kb, family)
    if (only.length && !only.includes(family)) continue
    if (!existsSync(join(SRC3D, family, 'build.py'))) say(`there is no assets/src3d/${family}/build.py`)
    if (!files.includes(low ? `${family}.glb` : `${family}.low.glb`)) say('its other level is missing: run assets/pack3d')
    const limit = contract.familyKB[low ? 'low' : 'high']
    if (kb > limit) say(`${kb.toFixed(0)} KB, the limit of a family is ${limit} KB`)
    const lines: string[] = []
    for (const node of nodes) {
      const name = node.getName()
      const rule = ruleOf(name)
      const { shape, problems: found } = measure(node, rule)
      found.forEach(text => say(`${name}: ${text}`))
      if (!low) {
        if (seen.has(name)) say(`${name} is also in ${seen.get(name)}`)
        seen.set(name, file)
        const group = rule?.together as string | undefined
        if (group) together.set(group, (together.get(group) ?? 0) + shape.triangles)
      }
      lines.push(`${name} ${shape.triangles}`)
      const painted = node.getMesh()?.listPrimitives().some(p => p.getMaterial()?.getName() === 'player')
      if (rule?.player && !painted) say(`${name} has no part with the material player`)
      if (rule?.tile && low && !name.endsWith('_low')) say(`${name} has no ${name}_low`)
    }
    const lights = new Set<Texture>() // one small picture more for what burns by night
    for (const material of root.listMaterials()) {
      const name = material.getName()
      if (name !== family && name !== 'player') say(`the material ${name} must be called ${family} or player`)
      if (material.getBaseColorFactor().some(v => v !== 1)) say(`the material ${name} must be white: its colour is in the atlas`)
      if (!material.getBaseColorTexture() || !material.getNormalTexture() || !material.getMetallicRoughnessTexture()) say(`the material ${name} lacks a picture`)
    }
    for (const material of root.listMaterials()) {
      const light = material.getEmissiveTexture()
      if (!light) continue
      lights.add(light)
      const strength = material.getExtension<EmissiveStrength>('KHR_materials_emissive_strength')?.getEmissiveStrength()
      if (strength !== 0) say(`the material ${material.getName()} burns by day: its emissive strength in the file must be 0`)
    }
    for (const light of lights) {
      const [side, size] = [Math.max(...light.getSize()!), light.getImage()!.length / 1024]
      if (side > 256 || size > 25) say(`the picture of the lights is ${side} px and ${size.toFixed(0)} KB, the limit is 256 px and 25 KB`)
    }
    const others = root.listTextures().length - lights.size
    if (others > 3 || lights.size > 1) say(`${others} pictures and ${lights.size} of lights, the limit is 3 and 1: one atlas for each family`)
    for (const texture of root.listTextures()) {
      const [w, h] = texture.getSize()!
      const side = low ? contract.textureLow : contract.texture
      if (texture.getMimeType() !== 'image/webp') say(`the picture ${texture.getName()} is not WebP`)
      if (Math.max(w, h) > side || w !== h || (w & (w - 1)) !== 0) say(`the picture ${texture.getName()} is ${w} x ${h}: a square of at most ${side} px, a power of two`)
    }
    console.log(`  ${file.padEnd(24)} ${kb.toFixed(0).padStart(5)} KB   triangles: ${lines.join(', ')}`)
  }
  // Loose pictures next to the models, such as the moving water. Those in art/ belong to the cards.
  for (const file of existsSync(FILES) ? readdirSync(FILES).filter(f => /\.(webp|hdr|ktx2)$/.test(f)) : []) {
    const kb = statSync(join(FILES, file)).size / 1024
    add('low', kb)
    add('high', kb)
    console.log(`  ${file.padEnd(24)} ${kb.toFixed(0).padStart(5)} KB`)
  }
  for (const [group, n] of together) if (n > 20000) problems.push(`${group}: ${n} triangles together, the limit is 20000`)
  for (const table of tables)
    for (const level of ['low', 'high'] as const) {
      console.log(`  ${`${table.name}, ${level}`.padEnd(24)} ${table[level].toFixed(0).padStart(5)} KB of ${table.limit[level]}`)
      if (table[level] > table.limit[level]) problems.push(`the table of ${table.name}, ${level} level: ${table[level].toFixed(0)} KB, the limit is ${table.limit[level]} KB`)
    }
  // Raw material from others must be named in the list of licences, with the word CC0 on its line.
  const licences = readFileSync(join(ROOT, 'assets/LICENSES.md'), 'utf8').split('\n')
  for (const file of walk(SRC3D).filter(f => /\.(jpe?g|png|webp|exr|hdr|tiff?|blend|obj|fbx|glb|gltf|ttf|otf|svg)$/i.test(f))) {
    const path = relative(ROOT, file)
    if (!licences.some(line => line.includes(basename(file)) && /CC0/.test(line))) problems.push(`${path} is not in assets/LICENSES.md as CC0`)
  }
  return problems
}

if (import.meta.main) {
  const problems = await check(process.argv.slice(2))
  if (problems.length) {
    console.error(problems.map(p => `assets/pack3d: ${p}`).join('\n'))
    process.exit(1)
  }
  console.log('assets/pack3d: every model keeps docs/ART3D.md')
}
