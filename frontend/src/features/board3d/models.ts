/**
 * The models of the table, from the files that `virtual:assets3d` lists. First comes the island with
 * its pieces and numbers, and nobody sees the table before all of that is here. Then the sea, then
 * the hall. Until those two arrive, and if they never do, plain ones of our own stand there (simple.ts).
 */
import {
  BufferAttribute,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  Texture,
  type BufferGeometry,
  type Material,
  type Object3D,
} from 'three'
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { files } from 'virtual:assets3d'
import type { Expansion, ExpansionType, Scene3D } from '@/features/expansions/parts'
import { isOwnFile } from '@/features/expansions/registry'
import { clearingDepth, markClearings, withClearings } from './clearing'
import { LOOKS, type Level } from './level'
import type { ModelFile } from './model-files'
import { playerMaterial, simpleMaterial } from './materials'
import { isOutlined, outlined, outlineOf } from './outline'
import { castersFirst } from './shadows'
import { shared } from './shared'
import { SIMPLE } from './simple'

export interface Part {
  geometry: BufferGeometry
  material: Material
  /** It carries the colour and the pattern of a player. */
  isPlayer: boolean
  /** The lines around a piece: drawn after it, and without a shadow. */
  isOutline?: boolean
  /** For its shadow, when its points do not stay where the file has them. */
  depth?: Material
}
export interface Model {
  parts: Part[]
  /** From a file, not one of our simple shapes. */
  isFinished: boolean
  /** Of a land: how high its ground is at each place of `Scene3D.clearings`. */
  grounds?: readonly number[]
}

/** The name of the material on the parts that carry the player, and the largest low texture. */
const PLAYER = 'player'
/** How strong the lights of a family burn by night, by its material. Above 2 they turn white. */
const SHINING: Readonly<Record<string, number>> = { pieces: 1.5, caravanas: 1.5, murallas: 0.7 }
const LOW_TEXTURE = 1024

/** What to look for, best first: `terrain_forest_a_low`, `terrain_forest_low`, `terrain_forest_a`… */
function namesFor(node: string, level: Level): string[] {
  const base = node.replace(/_[ab]$/, '')
  const names = node === base ? [node] : [node, base]
  return level === 'low' ? [...names.map(name => `${name}_low`), ...names] : names
}

/** The files of the game by what is in them, in the order in which a player needs them. */
const STAGES = [/^(terrain_|road|settlement|city|robber|token|die)/, /^sea(_large)?$/, /^table$/]
const SEA = 1
/** The water, the shore and the rim of the island of 5 and 6 players: only their games load it. */
const LARGE = 'sea_large'
const stageOf = ({ nodes }: ModelFile) =>
  STAGES.findIndex(stage => nodes.some(node => stage.test(node)))

/** What comes from a file. Of these there is no simple shape, except where that looks well. */
const promised = new Set(files.flatMap(({ nodes }) => nodes.map(node => node.replace(/_low$/, ''))))
const STANDS_IN = 'port_sign'

/** The pauses before each new try for a file that did not arrive, in ms. */
const PAUSES = [1000, 3000, 9000]
/** On a fast line the sea is there this soon after the island, in ms, and both are seen together. */
const TOGETHER = 400
const pause = (ms: number) => new Promise<null>(resolve => setTimeout(() => resolve(null), ms))

/** The name of a file without its level: `pieces`. */
const familyOf = ({ url }: ModelFile) => url.replace(/^.*\/|(\.low)?\.glb.*$/g, '')

/** `<family>.low.glb` replaces `<family>.glb` in the low level only. */
function ofLevel(all: ModelFile[], level: Level): ModelFile[] {
  if (level !== 'low') return all.filter(file => !file.low)
  const lighter = new Set(all.filter(file => file.low).map(familyOf))
  return all.filter(file => file.low || !lighter.has(familyOf(file)))
}

/** Which files a level needs in a game without an expansion. */
export const filesFor = (level: Level, isLarge = false) =>
  ofLevel(
    files.filter(
      file =>
        stageOf(file) >= 0 && !isOwnFile(familyOf(file)) && (isLarge || !file.nodes.includes(LARGE))
    ),
    level
  )

/** What an expansion brings to the table. */
export type OwnLayer = NonNullable<Expansion<ExpansionType>['Layer3D']>

function ownFiles({ files: names }: OwnLayer, level: Level): ModelFile[] {
  const missing = names.find(name => !files.some(file => familyOf(file) === name))
  if (missing) throw new Error(`public/assets3d has no ${missing}.glb`)
  return ofLevel(
    files.filter(file => names.includes(familyOf(file))),
    level
  )
}

let loader: Promise<GLTFLoader> | undefined
function getLoader(needsDecoder: boolean) {
  loader ??= import('three/examples/jsm/loaders/GLTFLoader.js').then(
    module => new module.GLTFLoader(),
    (error: unknown) => {
      loader = undefined // The next try asks again.
      throw error
    }
  )
  if (!needsDecoder) return loader
  return Promise.all([loader, import('three/examples/jsm/libs/meshopt_decoder.module.js')]).then(
    ([ready, { MeshoptDecoder }]) => ready.setMeshoptDecoder(MeshoptDecoder)
  )
}

/** Half the pixels each way until the picture is small enough for a weak device. */
function shrink(texture: Texture) {
  const image = texture.image as ImageBitmap | HTMLImageElement | null
  if (!image || Math.max(image.width, image.height) <= LOW_TEXTURE) return
  const scale = LOW_TEXTURE / Math.max(image.width, image.height)
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(image.width * scale)
  canvas.height = Math.round(image.height * scale)
  canvas.getContext('2d')?.drawImage(image, 0, 0, canvas.width, canvas.height)
  texture.image = canvas
  texture.needsUpdate = true
}

/** Packed numbers are whole and small: they cannot hold a place outside of their range. */
const PACKED = ['position', 'normal', 'tangent'] as const

/** A copy with every point where the file puts it. */
function moved(source: BufferGeometry, place: Matrix4): BufferGeometry {
  const geometry = source.clone()
  if (place.equals(new Matrix4())) return geometry
  for (const name of PACKED) {
    const packed = geometry.getAttribute(name)
    if (!packed || (packed.array instanceof Float32Array && !('data' in packed))) continue
    const { count, itemSize } = packed
    const loose = new BufferAttribute(new Float32Array(count * itemSize), itemSize)
    for (let i = 0; i < count; i++) {
      for (let part = 0; part < itemSize; part++) {
        loose.setComponent(i, part, packed.getComponent(i, part))
      }
    }
    geometry.setAttribute(name, loose)
  }
  return geometry.applyMatrix4(place)
}

const texturesOf = (material: Material) =>
  Object.values(material).filter((value): value is Texture => value instanceof Texture)

/** The models of one level. Outside React: `subscribe` tells when a file has arrived. */
export class Models {
  private made = new Map<string, Model>()
  private nodes = new Map<string, Object3D>()
  private listeners = new Set<() => void>()
  private version = 0
  private isGone = false
  private loading: Promise<void> | null = null
  private send: ((textures: Texture[]) => Promise<void>) | null = null
  /** The pictures of the island: there is no canvas yet when they arrive. */
  private unsent: Texture[] = []
  private isLaid = false
  /** What the expansion of the game draws. Null without one, and until the island is here. */
  own: Scene3D | null = null

  constructor(
    readonly level: Level,
    readonly isLarge = false,
    private readonly ownLayer: OwnLayer | null = null
  ) {}

  subscribe = (listener: () => void) => {
    this.listeners.add(listener)
    return () => void this.listeners.delete(listener)
  }
  getVersion = () => this.version

  /** The land, the pieces and the numbers are here: the table may be seen. */
  hasIsland = () => this.isLaid

  /** To be called when the table is on the screen: only then what is still missing joins it. */
  tellSeen = () => {}

  /** The canvas says how to send pictures to the card before anything shows them. */
  sendWith(send: ((textures: Texture[]) => Promise<void>) | null) {
    this.send = send
    if (send && this.unsent.length > 0) void send(this.unsent.splice(0))
  }

  /**
   * Fetches the files once, and settles when each one is here or was given up. It fails when a part
   * of the island does not come: then there is no table to show.
   */
  load = () => (this.loading ??= this.fetchAll())

  private async fetchAll() {
    this.isGone = false // React may leave the table and come back to it.
    const isSeen = new Promise<void>(resolve => {
      this.tellSeen = resolve
    })
    const [island, ...others] = STAGES.map((_, stage) =>
      stage === SEA && this.ownLayer?.hasSea
        ? []
        : filesFor(this.level, this.isLarge).filter(file => stageOf(file) === stage)
    )
    const [seas, ...rest] = others
    const later = rest.flat()
    // The pieces of an expansion are a part of the island: without them nobody could play on it.
    const extra = this.ownLayer && ownFiles(this.ownLayer, this.level)
    const [own, scenes] = await Promise.all([
      this.ownLayer?.load(),
      Promise.all([...island, ...(extra ?? [])].map(file => this.fetch(file))),
    ])
    const coming = Promise.all(seas.map(file => this.fetchOrNot(file)))
    const soon = await Promise.race([coming, pause(TOGETHER)])
    if (this.isGone) return
    if (soon) scenes.push(...soon.filter(scene => scene !== null))
    this.unsent = scenes.flatMap(scene => this.dress(scene))
    this.own = own ?? null
    this.isLaid = true
    this.add(scenes)

    // The card is busy with the first picture. More work now would only make that later.
    await isSeen
    if (!soon) for (const scene of await coming) await this.join(scene)
    for (const file of later) await this.join(await this.fetchOrNot(file))
  }

  private async join(scene: Object3D | null) {
    if (!scene || this.isGone) return
    await this.send?.(this.dress(scene))
    if (!this.isGone) this.add([scene])
  }

  /** For what has a stand-in: null when it does not come. */
  private fetchOrNot(file: ModelFile): Promise<Object3D | null> {
    return this.fetch(file).catch((error: unknown) => {
      if (!this.isGone) console.warn('board3d: our plain shape stays for', file.url, error)
      return null
    })
  }

  private async fetch(file: ModelFile): Promise<Object3D> {
    for (const wait of [...PAUSES, null]) {
      try {
        return (await (await getLoader(file.meshopt)).loadAsync(file.url)).scene
      } catch (error) {
        if (wait === null || this.isGone) throw error
        await pause(wait)
      }
    }
    throw new Error('unreachable')
  }

  /** Gives the parts of the players their material, and returns every picture of the file. */
  private dress(scene: Object3D): Texture[] {
    const painted = new Map<Material, Material>()
    const pictures = new Set<Texture>()
    scene.traverse(object => {
      if (!(object instanceof Mesh)) return
      const material = object.material as Material
      for (const texture of texturesOf(material)) {
        if (this.level === 'low' && !pictures.has(texture)) shrink(texture)
        pictures.add(texture)
      }
      if (material.name !== PLAYER || !(material instanceof MeshStandardMaterial)) return
      const own =
        painted.get(material) ?? playerMaterial(material, object.geometry.hasAttribute('uv1'))
      painted.set(material, own)
      object.material = own
    })
    return [...pictures]
  }

  private add(scenes: Object3D[]) {
    for (const scene of scenes) {
      scene.traverse(object => {
        if (object.name && !this.nodes.has(object.name)) this.nodes.set(object.name, object)
      })
    }
    // What stood in for a file makes room. The models that are here stay as they are.
    for (const [node, { isFinished }] of this.made) if (!isFinished) this.made.delete(node)
    this.version++
    this.listeners.forEach(listener => listener())
  }

  /** The lantern of the robber and the fires of an expansion burn by night. True when something changed. */
  lightLantern(isNight: boolean): boolean {
    let hasChanged = false
    for (const { parts } of this.made.values()) {
      for (const { material } of parts) {
        const strength = SHINING[material.name]
        if (!strength || !(material instanceof MeshStandardMaterial)) continue
        const light = isNight ? strength : 0
        hasChanged ||= material.emissiveIntensity !== light
        material.emissiveIntensity = light
      }
    }
    return hasChanged
  }

  get(node: string): Model | null {
    const known = this.made.get(node)
    if (known) return known
    const model = this.fromFile(node) ?? simple(node)
    if (model) this.made.set(node, model)
    return model
  }

  private fromFile(node: string): Model | null {
    const name = namesFor(node, this.level).find(candidate => this.nodes.has(candidate))
    const root = name && this.nodes.get(name)
    if (!root) return null
    root.updateWorldMatrix(true, true)
    const parts: Part[] = []
    // On land, what an expansion puts there needs room.
    const clearings = node.startsWith('terrain_') ? this.own?.clearings : undefined
    let grounds: readonly number[] | undefined
    root.traverse(object => {
      if (!(object instanceof Mesh)) return
      let placed = moved(object.geometry as BufferGeometry, object.matrixWorld)
      if (clearings) {
        // The file may come again for another table: its own shape stays as it is.
        placed = placed.clone()
        grounds = markClearings(placed, clearings)
        withClearings(object.material as Material)
      }
      const geometry = LOOKS[this.level].shadows > 0 ? castersFirst(placed) : placed
      const material = object.material as Material
      parts.push({
        geometry,
        material: isOutlined(node) ? outlined(material, node) : material,
        isPlayer: material.name === PLAYER,
        ...(clearings && { depth: clearingDepth() }),
      })
    })
    if (parts.length > 0 && isOutlined(node)) {
      parts.push({ ...outlineOf(node), isPlayer: false, isOutline: true })
    }
    return parts.length > 0 ? { parts, isFinished: true, grounds } : null
  }

  dispose() {
    this.isGone = true
    this.isLaid = false
    this.loading = null
    this.unsent = []
    for (const { parts, isFinished } of this.made.values()) {
      if (!isFinished) continue
      for (const { geometry, material } of parts) {
        geometry.dispose()
        texturesOf(material).forEach(texture => texture.dispose())
        material.dispose()
      }
    }
    this.made.clear()
    this.nodes.clear()
  }
}

const simpleModels = new Map<string, Model>()
const simplePlayer = shared(playerMaterial())

function simple(node: string): Model | null {
  const known = simpleModels.get(node)
  if (known) return known
  if (promised.has(node) && node !== STANDS_IN) return null
  const shape = SIMPLE[node]?.()
  if (!shape) return null
  const parts: Part[] = []
  if (shape.body) parts.push({ geometry: shape.body, material: simpleMaterial, isPlayer: false })
  if (shape.player) parts.push({ geometry: shape.player, material: simplePlayer, isPlayer: true })
  const model = { parts, isFinished: false }
  simpleModels.set(node, model)
  return model
}
