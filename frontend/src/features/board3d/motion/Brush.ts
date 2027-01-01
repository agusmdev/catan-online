import {
  Group,
  Mesh,
  PointLight,
  Vector3,
  type Camera,
  type Object3D,
  type WebGLRenderer,
} from 'three'
import type { Dice, Hex, PublicView, ResourceTerrain, Seat } from '@/lib/engine/contract'
import type { TableCamera } from '../camera'
import { rollDice, type DiceRoll, type DieValue } from '../dice/roll'
import type { Level } from '../level'
import type { Lift, Lifts } from '../lift'
import type { Models, Part } from '../models'
import { throwShadow } from '../shadows'
import { terrainNodes } from '../terrain'
import { SEA_LEVEL } from '../simple'
import { HEX_WIDTH, worldOf, type Spot } from '../world'
import { answering, clock, peaksOf, withHops, type Answer } from './materials'
import { clamp } from './ease'
import { Soft } from './Soft'
import type { Anchor } from './story'
import { Swarm, type Pose } from './Swarm'

/** Where the eye goes for the winner: around a point, in the measures of the table. */
export interface Film {
  at: Vector3
  distance: number
  /** Radians over the table, and around it: 0 is where the player sits. */
  tilt: number
  yaw: number
  /** 0 is the player's own view, 1 only this. */
  weight: number
}

export interface Throw {
  dice: Dice
  seat: Seat
  seed: number
  /** They take the place of the dice on the screen. */
  stays: boolean
}

/** Where the panels are, in pixels of the window. */
export type Finder = (anchor: Anchor) => { x: number; y: number } | null

/** The top of the table under the frame of the sea. */
const TABLE = -0.23
/**
 * Where the dice may lie, best first, and the free table beside them for their sum: in front of the
 * island, or in open water near its corners when the picture ends there.
 */
const PLACES = {
  table: [{ x: -0.7, z: 7, y: TABLE, sum: { x: 1.15, z: 7 } }],
  water: [
    { x: 2.62, z: 4.5, y: SEA_LEVEL, sum: { x: 2.7, z: 6.15 } },
    { x: -2.62, z: 4.5, y: SEA_LEVEL, sum: { x: -2.7, z: 6.15 } },
    { x: 3.95, z: 2.75, y: SEA_LEVEL, sum: { x: 5.7, z: 3.5 } },
    { x: -3.95, z: 2.75, y: SEA_LEVEL, sum: { x: -5.7, z: 3.5 } },
  ],
}
/** The far edge of the table, for what is not on the screen. */
const AWAY: Spot = { x: 0, z: -5.6 }
/** Panels far from the canvas are not looked for further away than this. */
const FURTHEST = 11
/** At most this many hexes answer at the same time: a number is there twice, and a start has three. */
const ANSWERS = 3

/** The middle of the dice at rest, and the side of one. */
interface Rest extends Spot {
  y: number
  /** On the place of the dice of the screen. */
  isHome?: boolean
  sum: Spot
  side: number
}

/** A throw while it is on the table. */
interface Rolling {
  roll: DiceRoll
  at: Rest
  ms: number
  isUsed: boolean
  /** Where it was in the last frame: its shadow follows. */
  shown: string
}

interface Land {
  group: Group
  meshes: Mesh[]
  /** A material for each land that it has been, by terrain and source. */
  answers: Map<string, Answer>
}

/**
 * Everything a movement can paint with. A movement says for each frame how things are at that
 * moment, from nothing: what it does not say again is gone, and its pieces stand in their places.
 * So any movement can be cut at any time and nothing is left behind.
 */
export class Brush {
  readonly root = new Group()
  readonly isFull: boolean
  view!: PublicView
  isNight = false
  film: Film | null = null
  /** The eye leans towards this place, with this weight. */
  lean: { x: number; z: number; weight: number } | null = null

  private soft = new Soft()
  /**
   * One flame for who needs it: a lantern, or the light over the winner. It is always there, dark, as
   * one light more or less would make the graphics card build all its programs again.
   */
  private flame = new PointLight('#ffa14a', 0, 3, 1.6)
  private swarm: Swarm
  private lands: Land[] = []
  /** Never seen: the graphics card makes its programs from them. */
  private samples = new Group()
  private landsUsed = 0
  private lifted = new Set<string>()
  private liftedBefore = new Set<string>()
  private rolls = new Map<number, Rolling>()
  private frame: HTMLElement | null = null
  private find: Finder = () => null
  private exposure = 1
  /** The light of the hall, while it is dimmed. */
  private fullLight: number | null = null
  private hops = new WeakMap<object, ReturnType<typeof withHops>>()
  private peaks = new WeakMap<object, ReturnType<typeof peaksOf>>()

  constructor(
    readonly camera: TableCamera,
    readonly lifts: Lifts,
    readonly models: Models,
    level: Level
  ) {
    this.isFull = level !== 'low'
    this.swarm = new Swarm(models)
    if (this.isFull) this.root.add(this.flame)
    this.samples.visible = false
    this.root.add(this.swarm.group, this.soft.group, this.samples)
  }

  /** The element that the canvas fills. */
  setFrame(frame: HTMLElement | null) {
    this.frame = frame
  }
  setFinder(find: Finder) {
    this.find = find
  }

  begin(seconds: number) {
    clock.value = (clock.value + seconds) % 1000
    this.swarm.begin()
    this.soft.begin()
    this.landsUsed = 0
    this.film = null
    this.lean = null
    this.exposure = 1
    this.flame.intensity = 0
    ;[this.lifted, this.liftedBefore] = [this.liftedBefore, this.lifted]
    this.lifted.clear()
    for (const thrown of this.rolls.values()) thrown.isUsed = false
  }

  /** After all movements have painted. */
  flush(gl: WebGLRenderer, eye: Camera) {
    for (const key of this.liftedBefore) if (!this.lifted.has(key)) this.lifts.drop(key)
    for (const [key, thrown] of this.rolls) {
      const { roll, isUsed, ms } = thrown
      if (isUsed) {
        const { visible, position } = roll.root
        const shown = [visible, roll.moving() && ms, ...position.toArray()].join()
        if (shown !== thrown.shown) gl.shadowMap.needsUpdate = true
        thrown.shown = shown
        continue
      }
      roll.dispose()
      this.rolls.delete(key)
      gl.shadowMap.needsUpdate = true
    }
    this.lands.forEach(({ group }, index) => (group.visible = index < this.landsUsed))
    this.swarm.flush()
    this.soft.flush(gl, eye)
    if (this.exposure !== 1) {
      this.fullLight ??= gl.toneMappingExposure
      gl.toneMappingExposure = this.fullLight * this.exposure
    } else if (this.fullLight !== null) {
      gl.toneMappingExposure = this.fullLight
      this.fullLight = null
    }
  }

  // ---- Places ----

  /** The place on the table under a panel: what goes there slips under its edge. */
  anchor(where: Anchor): Spot {
    const seen = this.find(where)
    const box = this.frame?.getBoundingClientRect()
    if (!seen || !box) return AWAY
    const { x, z } = this.camera.atRest.ground({ x: seen.x - box.x, y: seen.y - box.y })
    const far = Math.max(1, Math.hypot(x, z) / FURTHEST)
    return { x: x / far, z: z / far }
  }

  /** The places of the island on the table. */
  get world() {
    return worldOf(this.view.board)
  }

  /** Pixels of the screen for one unit here. */
  pixels = (spot: Spot) => this.camera.atRest.toScreen(spot).w / HEX_WIDTH

  /** Makes a small thing big enough to be told apart on this screen. */
  readable = (spot: Spot, size: number, pixels: number, most: number) =>
    clamp(pixels / (size * this.pixels(spot)), 1, most)

  /** `stays`: on the dice of the screen, if there are any. */
  private restOfDice(stays: boolean): Rest {
    const free = this.camera.atRest.freeArea()
    const harbours = this.view.board.ports.map(({ edge }) => this.world.harbourSpot(edge))
    const room = (spot: Spot) =>
      Math.min(...harbours.map(({ x, z }) => Math.hypot(x - spot.x, z - spot.z)))
    const isSeen = (spot: Spot) => {
      const { x, y, w } = this.camera.atRest.toScreen(spot)
      const [dx, dy] = [Math.abs(x - free.x), Math.abs(y - free.y)]
      return dx < free.width / 2 - w * 0.45 && dy < free.height / 2 - w * 0.3
    }
    // The thrown dice take the place of those that the screen shows, and then give it back.
    const box = this.frame?.getBoundingClientRect()
    const home = stays && this.find({ lies: 'dice' })
    if (home && box) {
      const top = this.camera.atRest.ground({ x: home.x - box.x, y: home.y - box.y })
      const spot = { x: top.x, z: top.z + TABLE / Math.tan(this.camera.atRest.lens().tilt) }
      return { ...spot, y: TABLE, sum: spot, side: this.sideOfDie(spot), isHome: true }
    }
    const water = PLACES.water.filter(isSeen).sort((a, b) => room(b) - room(a))
    const best = PLACES.table.find(isSeen) ?? water[0]
    if (best) return { ...best, side: this.sideOfDie(best) }
    // The player looks at a part of the island: over it, where they see it.
    const spot = this.camera.atRest.ground({
      x: free.x + free.width * 0.2,
      y: free.y + free.height * 0.3,
    })
    return { ...spot, y: 0.32, sum: { x: spot.x, z: spot.z - 1 }, side: this.sideOfDie(spot) }
  }

  private sideOfDie = (at: Spot) => Math.min(0.62, this.readable(at, 0.3, 28, 2.1) * 0.3)

  // ---- Paint ----

  lift(key: string, lift: Lift) {
    this.lifted.add(key)
    this.lifts.set(key, lift)
  }
  put = (node: string, pose: Pose) => this.swarm.put(node, pose)
  puff: Soft['puff'] = (...puff) => this.soft.puff(...puff)
  patch: Soft['patch'] = (...patch) => this.soft.patch(...patch)
  /** Real light from a point: it falls on the land, the houses and whoever carries it. */
  light(at: Spot & { y: number }, power: number, reach: number, hue = '#ffa14a') {
    this.flame.position.set(at.x, at.y, at.z)
    this.flame.color.set(hue)
    this.flame.intensity = power
    this.flame.distance = reach
  }
  /** Less light in the whole hall. */
  dim(factor: number) {
    this.exposure = factor
  }

  /** The chimneys and the peaks of a hex. */
  peaksOf(hex: Hex) {
    const node = terrainNodes(this.view.board)[hex]
    const geometry = node && this.models.get(node)?.parts[0]?.geometry
    if (!geometry) return []
    const known = this.peaks.get(geometry) ?? peaksOf(geometry, 5)
    this.peaks.set(geometry, known)
    const { x, z } = this.world.hexSpots[hex]
    return known.map(peak => ({ x: peak.x + x, y: peak.y, z: peak.z + z }))
  }

  /** The land of a hex moves. It takes the place of the still one for as long as that lasts. */
  answer(hex: Hex, amount: number) {
    const content = this.view.board.hexes[hex]
    if (!this.isFull || content.type !== 'land' || this.landsUsed >= ANSWERS) return
    // Another mesh takes its place, with every tree on it, also where something stands now.
    if (this.models.own?.cleared?.(this.view, hex, null)) return
    const node = terrainNodes(this.view.board)[hex]
    const model = node && this.models.get(node)
    if (!model) return
    const land = (this.lands[this.landsUsed++] ??= this.newLand())
    model.parts.forEach((part, index) => {
      const mesh = (land.meshes[index] ??= new Mesh())
      const own = this.answerOf(land, part, content.terrain)
      own.amount.value = amount
      mesh.geometry = this.landOf(part.geometry, content.terrain)
      mesh.material = own.material
      mesh.receiveShadow = true
      throwShadow(mesh)
      land.group.add(mesh)
    })
    land.meshes.forEach((mesh, index) => (mesh.visible = index < model.parts.length))
    const { x, z } = this.world.hexSpots[hex]
    land.group.position.set(x, 0, z)
    this.lift(`hex-${hex}`, { isHidden: true })
  }

  private answerOf({ answers }: Land, { material }: Part, terrain: ResourceTerrain): Answer {
    const name = `${terrain} ${material.uuid}`
    const own = answers.get(name) ?? answering(material, terrain)
    answers.set(name, own)
    return own
  }

  private landOf(geometry: Mesh['geometry'], terrain: ResourceTerrain) {
    if (terrain !== 'pasture') return geometry
    const known = this.hops.get(geometry) ?? withHops(geometry)
    this.hops.set(geometry, known)
    return known
  }

  private newLand(): Land {
    const group = new Group()
    this.root.add(group)
    return { group, meshes: [], answers: new Map() }
  }

  /** Beside the dice at rest, in pixels of the window: their sum goes there. */
  sumSpot(): { x: number; y: number } | null {
    const box = this.frame?.getBoundingClientRect()
    if (!box) return null
    const at = this.restOfDice(false)
    const { x, y } = this.camera.atRest.toScreen(at.sum, at.y)
    // All of it where no panel is.
    const free = this.camera.atRest.freeArea()
    const [w, h] = [free.width / 2 - 52, free.height / 2 - 28]
    return {
      x: box.x + clamp(x, free.x - w, free.x + w),
      y: box.y + clamp(y, free.y - h, free.y + h),
    }
  }

  /** The dice at a moment of their throw. Null while their models are not here. */
  roll({ dice, seat, seed, stays }: Throw, ms: number): Rolling | null {
    let thrown = this.rolls.get(seed)
    if (!thrown) {
      const models = this.dieModels()
      if (!models) return null
      const at = this.restOfDice(stays)
      const from = this.anchor({ seat })
      const roll = rollDice(this.root, models, dice as [DieValue, DieValue], {
        from: Math.atan2(from.x - at.x, from.z - at.z),
        at,
        seed,
        side: at.side,
        spots: !this.isFull,
      })
      thrown = { roll, at, ms: 0, isUsed: true, shown: '' }
      this.rolls.set(seed, thrown)
    }
    thrown.isUsed = true
    thrown.roll.update((ms - thrown.ms) / 1000)
    thrown.ms = ms
    return thrown
  }

  private dieModels(): [Object3D, Object3D] | null {
    const [pale, red] = ['die', 'die_red'].map(node => {
      const model = this.models.get(node)
      if (!model) return null
      const die = new Group()
      for (const { geometry, material } of model.parts) {
        const mesh = new Mesh(geometry, material)
        mesh.castShadow = mesh.receiveShadow = true
        die.add(mesh)
      }
      return die
    })
    return pale && red && [pale, red]
  }

  /** Makes everything that a scene may need, unseen, so that the first one is as smooth as others. */
  warmUp(view: PublicView, nodes: readonly string[]) {
    this.view = view
    this.swarm.prepare(nodes)
    if (!this.isFull) return
    const land = (this.lands[0] ??= this.newLand())
    this.samples.clear()
    const known = new Set<string>()
    terrainNodes(view.board).forEach((node, hex) => {
      const content = view.board.hexes[hex]
      if (content.type !== 'land' || !node || known.has(node)) return
      known.add(node)
      this.peaksOf(hex)
      for (const part of this.models.get(node)?.parts ?? []) {
        const { material } = this.answerOf(land, part, content.terrain)
        this.samples.add(new Mesh(this.landOf(part.geometry, content.terrain), material))
      }
    })
  }

  dispose() {
    for (const { roll } of this.rolls.values()) roll.dispose()
    this.rolls.clear()
    // The pieces outlive this canvas, for example when the level changes in the middle of a movement.
    for (const key of [...this.lifted, ...this.liftedBefore]) this.lifts.drop(key)
    this.swarm.dispose()
    this.soft.dispose()
    this.root.removeFromParent()
  }
}
