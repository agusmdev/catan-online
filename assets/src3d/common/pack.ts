/**
 * From .build/<family>/ (raw.glb and three pictures, written by bake.py) to the files of the game:
 *   frontend/public/assets3d/<family>.glb       every node (with `lowApart` in family.json no `x_low`), colour at the full size, the rest at half
 *   frontend/public/assets3d/<family>.low.glb   for the low level: `x_low` in place of `x`, half the pixels,
 *                                               and nothing that `notLow` in family.json names
 * A family with lights also writes glow.png, 256 px at most and black outside the lights. It becomes the
 * emissive picture, with strength 0 in the file: the game sets `emissiveIntensity` when it is night.
 * `quality` in family.json lowers that of single pictures of the high file: many pieces on one large atlas.
 * Positions, normals and UVs are small integers inside -1..1, so no node carries a scale. The same
 * input gives the same bytes.
 */
import { Logger, type Material, NodeIO, type Primitive } from '@gltf-transform/core'
import { EXTMeshoptCompression, EXTTextureWebP, KHRMaterialsEmissiveStrength, KHRMeshQuantization } from '@gltf-transform/extensions'
import { dedup, prune, reorder, weld } from '@gltf-transform/functions'
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer'
import { existsSync } from 'node:fs'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { join } from 'node:path'
import sharp from 'sharp'

const SRC3D = join(import.meta.dir, '..')
const OUT = join(SRC3D, '../../frontend/public/assets3d')
const QUALITY = { base: 82, normal: 84, orm: 78 }
/** The low level is for slow lines too, and shows its pictures smaller. */
const LOW_QUALITY = { base: 74, normal: 74, orm: 64 }

const small: Record<string, [number, new (n: number) => Int16Array | Int8Array | Uint16Array | Uint8Array]> = {
  POSITION: [32767, Int16Array],
  NORMAL: [127, Int8Array],
  TEXCOORD_0: [65535, Uint16Array],
  COLOR_0: [255, Uint8Array],
}

/** Shares of whole numbers. What does not fit in its range stays as it is: a table, a pattern, and UVs
 * past 1, which repeat the atlas (the sea uses strips that way; three.js repeats by default). */
function shrink(prim: Primitive) {
  for (const semantic of prim.listSemantics()) {
    const rule = small[semantic]
    const accessor = prim.getAttribute(semantic)!
    const from = accessor.getArray()!
    if (semantic === 'COLOR_0' && from instanceof Uint16Array) {
      accessor.setArray(Uint8Array.from(from, v => Math.round(v / 257))).setNormalized(true)
      continue
    }
    if (!rule || accessor.getNormalized()) continue
    const [top, Kind] = rule
    if (from.some(v => Math.abs(v) > 1.0001 || (Kind.name.startsWith('U') && v < -0.0001))) continue
    const to = new Kind(from.length)
    for (let i = 0; i < from.length; i++) to[i] = Math.round(Math.max(-1, Math.min(1, from[i])) * top)
    accessor.setArray(to as never).setNormalized(true)
  }
}

async function encode(build: string, kind: keyof typeof QUALITY, side: number, low: boolean, own: Partial<typeof QUALITY> = {}) {
  const quality = low ? LOW_QUALITY[kind] : (own[kind] ?? QUALITY[kind])
  const image = sharp(join(build, `${kind}.png`)).removeAlpha().resize(side, side, { kernel: 'lanczos3' })
  return image.webp({ quality, effort: 6, smartSubsample: kind !== 'base' }).toBuffer()
}

export async function pack(family: string) {
  const build = join(SRC3D, '.build', family)
  const settings = JSON.parse(await readFile(join(build, 'family.json'), 'utf8'))
  const folder = settings.draft ? join(SRC3D, '.build/draft') : OUT
  await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready])
  const io = new NodeIO()
    .registerExtensions([EXTMeshoptCompression, EXTTextureWebP, KHRMaterialsEmissiveStrength, KHRMeshQuantization])
    .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
  await mkdir(folder, { recursive: true })
  for (const low of [false, true]) {
    const doc = await io.read(join(build, 'raw.glb'))
    doc.setLogger(new Logger(Logger.Verbosity.WARN))
    const root = doc.getRoot()
    root.getAsset().generator = 'Comarca assets/pack3d'
    const names = new Set(root.listNodes().map(n => n.getName()))
    for (const node of root.listNodes()) {
      const name = node.getName()
      if (low ? names.has(`${name}_low`) || settings.notLow?.includes(name) : settings.lowApart && name.endsWith('_low')) node.dispose()
    }
    const side = low ? settings.size / 2 : settings.size
    const pictures = await Promise.all([encode(build, 'base', side, low, settings.quality), encode(build, 'normal', side / 2, low, settings.quality), encode(build, 'orm', side / 2, low, settings.quality)])
    // In this order always, and not as each one gets ready: the same input gives the same file.
    const [base, normal, orm] = ['base', 'normal', 'orm'].map((kind, i) =>
      doc.createTexture(kind).setImage(pictures[i]).setMimeType('image/webp'),
    )
    const lights = existsSync(join(build, 'glow.png')) ? await sharp(join(build, 'glow.png')).removeAlpha().webp({ quality: 80, effort: 6 }).toBuffer() : null
    const glow = lights && doc.createTexture('glow').setImage(lights).setMimeType('image/webp')
    const materials = new Map<string, Material>()
    for (const node of root.listNodes()) {
      for (const prim of node.getMesh()?.listPrimitives() ?? []) {
        const name = prim.getMaterial()!.getName()
        materials.set(name, prim.getMaterial()!)
        if (name !== 'player') prim.setAttribute('TEXCOORD_1', null)
        shrink(prim)
      }
    }
    for (const material of materials.values()) {
      material
        .setBaseColorFactor([1, 1, 1, 1])
        .setMetallicFactor(1)
        .setRoughnessFactor(1)
        .setBaseColorTexture(base)
        .setNormalTexture(normal)
        .setMetallicRoughnessTexture(orm)
        .setOcclusionTexture(orm)
        .setDoubleSided(settings.doubleSided)
      if (!glow || material.getName() === 'player') continue
      const strength = doc.createExtension(KHRMaterialsEmissiveStrength).createEmissiveStrength().setEmissiveStrength(0)
      material.setEmissiveFactor([1, 1, 1]).setEmissiveTexture(glow).setExtension('KHR_materials_emissive_strength', strength)
    }
    doc.createExtension(KHRMeshQuantization).setRequired(true)
    doc.createExtension(EXTTextureWebP).setRequired(true)
    doc
      .createExtension(EXTMeshoptCompression)
      .setRequired(true)
      .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE })
    await doc.transform(prune({ keepAttributes: true }), dedup({ keepUniqueNames: true }), weld(), reorder({ encoder: MeshoptEncoder, target: 'size' }))
    const data = await io.writeBinary(doc)
    const file = join(folder, low ? `${family}.low.glb` : `${family}.glb`)
    await writeFile(file, data)
    const kb = (n: number) => `${(n / 1024).toFixed(0)} KB`
    const parts = root.listTextures().map(t => `${t.getName()} ${t.getSize()![0]} px ${kb(t.getImage()!.length)}`)
    console.log(`${low ? `${family}.low.glb` : `${family}.glb`}: ${kb(data.length)} (${parts.join(', ')}), content ${createHash('sha256').update(data).digest('hex').slice(0, 12)}`)
  }
}

if (import.meta.main) for (const family of process.argv.slice(2)) await pack(family)
