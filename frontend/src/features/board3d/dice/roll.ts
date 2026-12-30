/**
 * The roll of the dice on the 3D table.
 *
 *   const roll = rollDice(table, models, [3, 4], { from: 0 })
 *   // in each frame: roll.update(seconds since the last one), and draw again while it is true
 *   roll.finish()  // the next move came: what is left takes a moment
 *   roll.dispose() // the dice leave the table
 *
 * The throw is real physics (physics.ts), but it never decides anything. The solver throws two
 * blank cubes. Where they end is known before the first frame, so each die is put into its cube
 * with the face that the server rolled where the top will be. A cube looks the same after such a
 * turn, so nobody can see it, and no throw can end on another number.
 */
import {
  DataTexture,
  Group,
  LinearFilter,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  type Object3D,
  PlaneGeometry,
  Quaternion,
  Vector3,
} from 'three'
import { FRAMES_PER_SECOND, POSE, random, simulate, type Throw } from './physics'
import { THROWS } from './throws'

export type DieValue = 1 | 2 | 3 | 4 | 5 | 6

/** Where each number is on the model `die`. Opposite faces add up to 7. */
export const FACES: Record<DieValue, readonly [number, number, number]> = {
  1: [0, 1, 0],
  2: [0, 0, 1],
  3: [1, 0, 0],
  4: [-1, 0, 0],
  5: [0, 0, -1],
  6: [0, -1, 0],
}

/** Side of a die in units of the board (docs/ART3D.md). */
export const DIE_SIDE = 0.3
/** What is left of a throw takes this long when the next move comes, in seconds. */
const HURRY = 0.12
/** The dice grow out of the hand, in seconds. */
const APPEAR = 0.07
/** The last bit to lying perfectly flat, in frames. */
const FLATTEN = 8

export interface RollOptions {
  /** Where the player sits who rolls: the angle about Y from +Z, the near side, towards +X. */
  from: number
  /** The dice simply lie there: reduced motion, a reload, a hidden tab. */
  quick?: boolean
  /** Where the dice come to rest, on the table. Their middle, in the space of the parent. */
  at?: { x: number; y?: number; z: number }
  /** Side of a die. Make it bigger when the table is far away: see `readableSide`. */
  side?: number
  /** The same seed gives the same throw, so everybody at the table can see the same one. */
  seed?: number
  /** Dark spots under the dice, for a scene without shadows. */
  spots?: boolean
}

export interface DiceRoll {
  root: Group
  /** Goes on by some seconds. True while something still moves: draw again. */
  update: (seconds: number) => boolean
  moving: () => boolean
  /** Shows the end within a moment. It never jumps. */
  finish: () => void
  dispose: () => void
}

/** The side that a die needs to be read, when one unit of the board is so many px on screen. */
export const readableSide = (pixelsPerUnit: number, pixels = 26) =>
  Math.min(0.8, Math.max(DIE_SIDE, pixels / pixelsPerUnit))

const UP = new Vector3(0, 1, 0)

/** The turn of the die inside its cube, so that `value` is on top at the end. */
function fit(end: Quaternion, value: DieValue, quarter: number): Quaternion {
  const top = UP.clone().applyQuaternion(end.clone().invert())
  const axis = (['x', 'y', 'z'] as const).reduce((a, b) =>
    Math.abs(top[b]) > Math.abs(top[a]) ? b : a
  )
  const side = new Vector3()
  side[axis] = Math.sign(top[axis])
  const face = new Vector3(...FACES[value])
  return new Quaternion()
    .setFromUnitVectors(face, side)
    .multiply(new Quaternion().setFromAxisAngle(face, (quarter * Math.PI) / 2))
}

let spotPicture: DataTexture | undefined

function spot(): Mesh<PlaneGeometry, MeshBasicMaterial> {
  if (!spotPicture) {
    const size = 32
    const pixels = new Uint8Array(size * size * 4)
    for (let i = 0; i < size * size; i++) {
      const x = ((i % size) + 0.5) / (size / 2) - 1
      const y = (Math.floor(i / size) + 0.5) / (size / 2) - 1
      const inside = Math.max(0, 1 - Math.hypot(x, y))
      pixels[i * 4 + 3] = 255 * inside * inside * (3 - 2 * inside)
    }
    spotPicture = new DataTexture(pixels, size, size)
    spotPicture.magFilter = LinearFilter
    spotPicture.needsUpdate = true
  }
  const material = new MeshBasicMaterial({ map: spotPicture, transparent: true, depthWrite: false })
  const mesh = new Mesh(new PlaneGeometry(1, 1).rotateX(-Math.PI / 2), material)
  mesh.renderOrder = 1
  return mesh
}

/** The last throws that were computed. The first one of a visit takes a tenth of a second. */
const computed = new Map<number, Throw>()

function throwOf(index: number): Throw {
  const known = computed.get(index)
  if (known) return known
  const thrown = simulate(THROWS[index])
  if (computed.size >= 4) computed.delete([...computed.keys()][0])
  computed.set(index, thrown)
  return thrown
}
const indexOf = (next: () => number) => Math.floor(next() * THROWS.length)

/** The throw of this seed. Compute it ahead of time, when nobody waits for it. */
export const throwFor = (seed: number): Throw => throwOf(indexOf(random(seed)))

/** One die in a throw: where it is at any time, with the right face up at the end. */
function flight(thrown: Throw, die: number, value: DieValue, quarter: number) {
  const { frames, count } = thrown
  const start = (frame: number) => (frame * 2 + die) * POSE
  const placeAt = (frame: number, out: Vector3) => out.fromArray(frames, start(frame))
  const turnAt = (frame: number, out: Quaternion) => out.fromArray(frames, start(frame) + 3)

  const last = count - 1
  const end = turnAt(last, new Quaternion())
  const inside = fit(end, value, quarter)
  // The solver leaves a die a hair off flat. This is what is missing.
  const top = new Vector3(...FACES[value]).applyQuaternion(end.clone().multiply(inside))
  const missing = new Quaternion().setFromUnitVectors(top, UP)
  const low = placeAt(last, new Vector3()).y - 0.5

  const place = new Vector3()
  const nextPlace = new Vector3()
  const turn = new Quaternion()
  const nextTurn = new Quaternion()
  const part = new Quaternion()

  return (frame: number, mesh: Object3D) => {
    const before = Math.min(last, Math.floor(frame))
    const after = Math.min(last, before + 1)
    const between = Math.min(1, frame - before)
    placeAt(before, place).lerp(placeAt(after, nextPlace), between)
    turnAt(before, turn).slerp(turnAt(after, nextTurn), between)
    const flat = Math.min(1, Math.max(0, 1 - (last - frame) / FLATTEN))
    place.y -= low * flat
    mesh.position.copy(place)
    mesh.quaternion.copy(part.identity().slerp(missing, flat)).multiply(turn).multiply(inside)
  }
}

/**
 * Throws the dice onto `parent`, whose Y = 0 is the top of the table unless `at` says otherwise.
 * `models` are the pale die and the red one, in the order of the results. They are copied, so the
 * same pair serves every roll.
 */
export function rollDice(
  parent: Object3D,
  models: readonly [Object3D, Object3D],
  results: readonly [DieValue, DieValue],
  { from, quick = false, at, side = DIE_SIDE, seed, spots = false }: RollOptions
): DiceRoll {
  const next = random(seed ?? Math.floor(Math.random() * 2 ** 31))
  const thrown = throwOf(indexOf(next))
  const last = thrown.count - 1
  const quarters = [Math.floor(next() * 4), Math.floor(next() * 4)]

  // The middle of the dice at rest is the origin of `table`, in sides of a die.
  const rest = [0, 1].map(die => thrown.frames.subarray((last * 2 + die) * POSE))
  const table = new Group()
  table.position.set(-(rest[0][0] + rest[1][0]) / 2, 0, -(rest[0][2] + rest[1][2]) / 2)
  const root = new Group()
  root.name = 'dice'
  root.add(table)
  root.position.set(at?.x ?? 0, at?.y ?? 0, at?.z ?? 0)
  root.rotation.y = from
  root.scale.setScalar(side)

  const dice = models.map((model, i) => {
    // The model keeps its own scale inside, so that this one is a die of side 1.
    const holder = new Group()
    const die = model.clone()
    die.applyMatrix4(new Matrix4().makeScale(1 / DIE_SIDE, 1 / DIE_SIDE, 1 / DIE_SIDE))
    holder.add(die)
    holder.userData.value = results[i]
    const shade = spots ? spot() : null
    table.add(holder, ...(shade ? [shade] : []))
    return { holder, shade, pose: flight(thrown, i, results[i], quarters[i]) }
  })

  let time = quick ? thrown.length : 0
  let pace = 1

  const show = () => {
    const frame = Math.min(last, time * FRAMES_PER_SECOND)
    const size = quick ? 1 : Math.min(1, 0.3 + (0.7 * time) / APPEAR)
    for (const { holder, shade, pose } of dice) {
      pose(frame, holder)
      holder.scale.setScalar(size)
      if (!shade) continue
      const height = Math.max(0, holder.position.y - 0.5)
      shade.position.set(holder.position.x, 0.01, holder.position.z)
      shade.scale.setScalar(1.75 + height * 0.5)
      shade.material.opacity = (0.75 * size) / (1 + height * 1.6)
    }
  }
  const moving = () => time < thrown.length

  show()
  parent.add(root)

  return {
    root,
    moving,
    update(seconds) {
      if (!moving()) return false
      time = Math.min(thrown.length, time + Math.max(0, seconds) * pace)
      show()
      return moving()
    },
    finish() {
      pace = Math.max(pace, (thrown.length - time) / HURRY)
    },
    dispose() {
      root.removeFromParent()
      for (const { shade } of dice) {
        shade?.geometry.dispose()
        shade?.material.dispose()
      }
    },
  }
}
