import { CONTROLS, RING, type CameraStatus, type Insets } from '@/features/board/camera'
import type { Bounds, Point } from '@/features/board/geometry'
import { UNIT } from '@/features/board/Sprite'
import { findRoom, WHOLE, type Room } from '@/features/board/room'
import { HEX_WIDTH, type Spot } from './world'

/** Where the camera looks, from how far, and how steeply (radians over the table). */
interface Pose extends Spot {
  distance: number
  tilt: number
  /** Longer than 1 brings things nearer, shorter shows more of the hall. Always 1 but in the shot. */
  lens: number
}

export interface Seen extends Point {
  /** Width of a hexagon there, in CSS pixels. */
  w: number
}

type Solid = Spot & { y: number }

const DEGREE = Math.PI / 180
/** From nearly level with the table to nearly above it. */
const TILT = { least: 34 * DEGREE, most: 82 * DEGREE }
/**
 * The view of the game: how steeply it looks, and how far the eye is in widths of the picture, where
 * less is closer and more dramatic. A wide window has room for the depth of the table, and shows some
 * of the hall over its far edge. Lower than this, a city hides a part of the number behind it.
 */
export const VIEWS = {
  tall: { tilt: 64 * DEGREE, lens: 1.75 },
  low: { tilt: 54 * DEGREE, lens: 1.75 },
  wide: { tilt: 44 * DEGREE, lens: 1.3 },
}
/** A lower window than this, as a phone on its side has, needs its height for the island, in px. */
const LOW = 560
const viewFor = ({ width, height }: { width: number; height: number }) =>
  VIEWS[height > width ? 'tall' : height < LOW ? 'low' : 'wide']
/** Closest view: a hexagon this wide in CSS pixels, or more if fingers need it. */
const CLOSEST = 250
/** Air around the island, as a part of the free area. */
const AIR = 0.995
/** How fast the camera closes in on its goal, as a time constant in ms. */
const PACE = { wheel: 50, move: 90, back: 100, inertia: 325 }
/** Pixels per ms below which a release is not a throw. */
const THROW = 0.08
/** How far from the middle of the island the camera may look when it is close. */
const REACH = { x: 4.4, z: 4 }

/** Somebody who has just sat down: the eye is over the near edge of the table and sees the hall. */
const SEATED: Pose = { x: 0, z: -7, distance: 21, tilt: 11 * DEGREE, lens: 0.62 }
/** How long they look at the hall, and how long they take to rise over the island, in ms. */
export const SHOT = { looks: 500, rises: 2000 }

const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches
const between = (low: number, value: number, high: number) => Math.min(high, Math.max(low, value))

/**
 * The eye of a person who sits at the table: it looks down at the island, never turns around it, and
 * can always see all of it. Outside React, like the camera of the flat board, whose gestures and
 * buttons drive this one too. It only does arithmetic: the scene copies it before each frame.
 */
export class TableCamera {
  private pose: Pose = { x: 0, z: 0, distance: 20, tilt: VIEWS.wide.tilt, lens: 1 }
  /** Where the camera is going, or null at rest or under a finger. */
  private goal: Pose | null = null
  /** The view to return to after `approach`. A gesture of the player's own forgets it. */
  private origin: (Pose & { fitted: boolean }) | null = null
  private isHeld = false
  /**
   * The opening shot: from the chair to the view of the game. It is only a way for the eye to come
   * there, so all else in here speaks of the view it comes to, and it can end at any moment.
   */
  private shot: { start: number | null; goal: Pose; onEnd: () => void } | null = null
  private pace = PACE.move
  private frame = 0
  private last = 0
  private size = { width: 0, height: 0 }
  private insets = { top: 0, right: 0, bottom: 0, left: 0 }
  private outline: Solid[] = []
  /** Corners, numbers and harbours, each as the points of its box. */
  private parts: Solid[][] = []
  /** How the island lies clear of the things on the table. */
  private room = WHOLE
  private focal = 1000
  private neededW = 0
  private status: CameraStatus = { fitted: true, closest: false, density: null }
  private statusListeners = new Set<() => void>()
  private moveListeners = new Set<() => void>()

  // ---- For React: useSyncExternalStore ----

  subscribe = (listener: () => void) => {
    this.statusListeners.add(listener)
    return () => void this.statusListeners.delete(listener)
  }
  getStatus = () => this.status

  /** Calls back after every change of the view. */
  onMove = (listener: () => void) => {
    this.moveListeners.add(listener)
    return () => void this.moveListeners.delete(listener)
  }

  /** The camera moves by itself or under a finger. */
  get isMoving() {
    return this.isHeld || this.goal !== null || this.shot !== null
  }

  // ---- The opening shot ----

  get isOpening() {
    return this.shot !== null
  }

  /** Takes the chair, before the first picture. Then `rise`, or `stand`. */
  sit(onEnd: () => void) {
    this.stop()
    this.shot = { start: null, goal: this.pose, onEnd }
    this.pose = SEATED
  }

  /** The hall is there: looks at it, and rises. */
  rise() {
    if (!this.shot || this.shot.start !== null) return
    this.shot.start = performance.now()
    this.frame = requestAnimationFrame(this.film)
  }

  /** The view of the game, at once. */
  stand() {
    const { shot } = this
    if (!shot) return
    this.stop()
    this.shot = null
    this.set(shot.goal)
    shot.onEnd()
  }

  /**
   * The view of now, or in the shot the one that it comes to. For what is laid on the table by how it
   * looks and then stays there: numbers that lean, dice that land beside a panel.
   */
  readonly atRest = {
    toScreen: (spot: Spot, y = 0) => this.toScreen(spot, y, this.restPose),
    ground: (at: Point) => this.ground(at, this.restPose),
    lens: () => this.lens(this.restPose),
    freeArea: () => this.free(),
  }
  private get restPose() {
    return this.shot?.goal ?? this.pose
  }

  private film = (now: number) => {
    const { shot } = this
    if (!shot || shot.start === null) return
    const way = between(0, (now - shot.start - SHOT.looks) / SHOT.rises, 1)
    if (way === 1) return this.stand()
    const share = way * way * (3 - 2 * way)
    const mix = (key: keyof Pose) => SEATED[key] + (shot.goal[key] - SEATED[key]) * share
    this.set({
      x: mix('x'),
      z: mix('z'),
      distance: mix('distance'),
      tilt: mix('tilt'),
      lens: mix('lens'),
    })
    this.frame = requestAnimationFrame(this.film)
  }

  stop() {
    cancelAnimationFrame(this.frame)
    this.frame = 0
    this.goal = null
  }

  // ---- Layout ----

  layout(
    size: { width: number; height: number },
    insets: Insets,
    outline: Solid[],
    parts: Solid[][] = []
  ) {
    if (!size.width || !size.height) return
    const { top = 0, right = 0, bottom = 0, left = 0 } = insets
    const isFirst = this.size.width === 0
    const isPanel = !this.shot && size.width === this.size.width && size.height === this.size.height
    const wasFitted = this.status.fitted
    this.outline = outline
    this.parts = parts
    if (isPanel) {
      // The free part has another middle: what is on screen stays there, and glides from it.
      const next = this.free({ top, right, bottom, left })
      this.pose = { ...this.pose, ...this.ground(next) }
    }
    const isLeant = !isFirst && this.pose.tilt !== viewFor(this.size).tilt
    this.size = size
    this.insets = { top, right, bottom, left }
    const { tilt: standing, lens } = viewFor(size)
    this.focal = lens * Math.min(size.width, size.height * 1.25)
    // Another shape of window has another view, as when a tablet is turned, unless the player leant it.
    if (!isLeant && !this.shot) this.pose = { ...this.pose, tilt: standing }
    const whole = this.fitted(this.shot ? standing : this.pose.tilt)
    const between = { left, top, right: size.width - right, bottom: size.height - bottom }
    this.room = findRoom(insets.things ?? [], between, room =>
      this.partsOnScreen(this.placed(whole, room))
    )
    if (this.shot) {
      this.shot.goal = this.fit(standing)
      return this.set(this.pose)
    }
    const follow = (pose: Pose) => (wasFitted ? this.fit(pose.tilt) : this.clamp(pose))
    if (this.goal) this.goal = follow(this.goal)
    if (this.goal || this.isHeld) return this.set(this.pose)
    if (isPanel) return this.go(follow(this.pose), PACE.move)
    this.set(follow(this.pose))
  }

  /** Lets the player come close enough for hexagons of this width. */
  allow(w: number) {
    this.neededW = w
    this.report()
  }

  /** The part of the board that no panel covers. */
  private free({ top, right, bottom, left } = this.insets) {
    const { width, height } = this.size
    return {
      width: Math.max(1, width - left - right),
      height: Math.max(1, height - top - bottom),
      x: (width + left - right) / 2,
      y: (height + top - bottom) / 2,
    }
  }

  // ---- Between the table and the screen: CSS pixels from the top left of the board element ----

  private project({ x, y, z }: Solid, pose: Pose) {
    const sin = Math.sin(pose.tilt)
    const cos = Math.cos(pose.tilt)
    const dz = z - pose.z
    const depth = Math.max(0.1, pose.distance - y * sin - dz * cos)
    const scale = (this.focal * pose.lens) / depth
    return { x: (x - pose.x) * scale, y: (dz * sin - y * cos) * scale, scale }
  }

  toScreen = (spot: Spot, y = 0, pose = this.pose): Seen => {
    const free = this.free()
    const seen = this.project({ ...spot, y }, pose)
    return { x: free.x + seen.x, y: free.y + seen.y, w: seen.scale * HEX_WIDTH }
  }

  /** The point of the table under a point of the screen. */
  ground({ x, y }: Point, pose = this.pose): Spot {
    const free = this.free()
    const sin = Math.sin(pose.tilt)
    const cos = Math.cos(pose.tilt)
    const focal = this.focal * pose.lens
    const right = (x - free.x) / focal
    const down = (y - free.y) / focal
    // Never above the horizon.
    const depth = (pose.distance * sin) / Math.max(0.12, sin + down * cos)
    return { x: pose.x + right * depth, z: pose.z + (pose.distance - depth) / cos }
  }

  /** A CSS transform that lays the flat world of features/board on the table. */
  flatTransform(toWorld: (point: Point) => Spot): string {
    const free = this.free()
    const { x, z, distance, tilt, lens } = this.pose
    const focal = this.focal * lens
    const step = toWorld({ x: 1 / UNIT, y: 1 / UNIT })
    const [sin, cos] = [Math.sin(tilt), Math.cos(tilt)]
    // Depth over the focal length for a point (u, v) of the flat world: far - v * lean.
    const lean = (step.z * cos) / focal
    const far = (distance + z * cos) / focal
    const across = [step.x, -free.x * lean, -x + free.x * far]
    const down = [0, step.z * sin - free.y * lean, -z * sin + free.y * far]
    return `matrix3d(${[across[0], down[0], 0, 0, across[1], down[1], 0, -lean, 0, 0, 1, 0, across[2], down[2], 0, far].join()})`
  }

  /** What three.js needs to draw exactly what `toScreen` says. */
  lens(pose = this.pose) {
    const { width, height } = this.size
    const { x, z, distance, tilt } = pose
    const free = this.free()
    return {
      width,
      height,
      fov: (2 * Math.atan(height / 2 / (this.focal * pose.lens))) / DEGREE,
      shift: { x: width / 2 - free.x, y: height / 2 - free.y },
      position: [x, Math.sin(tilt) * distance, z + Math.cos(tilt) * distance] as const,
      target: [x, 0, z] as const,
      tilt,
    }
  }

  /** The part of the picture that no panel covers, with its middle. */
  freeArea = () => this.free()

  /** From how far a width of the table fills the free area. */
  distanceFor(width: number) {
    const free = this.free()
    return (this.focal * width) / Math.min(free.width, free.height * 1.35)
  }

  // ---- Limits ----

  /** The whole island, clear of the things on the table, seen as steeply as this. */
  private fit = (tilt: number) => this.placed(this.fitted(tilt), this.room)

  private placed(pose: Pose, { size, dx, dy }: Room): Pose {
    const distance = pose.distance / size
    const step = distance / this.focal
    return {
      ...pose,
      distance,
      x: pose.x - dx * step,
      z: pose.z - (dy * step) / Math.sin(pose.tilt),
    }
  }

  /** The boxes of the corners, numbers and harbours, in CSS pixels. */
  partsOnScreen(pose = this.pose): Bounds[] {
    const free = this.free()
    return this.parts.map(points => {
      const seen = points.map(point => this.project(point, pose))
      const [xs, ys] = [seen.map(({ x }) => x), seen.map(({ y }) => y)]
      return {
        left: free.x + Math.min(...xs),
        top: free.y + Math.min(...ys),
        right: free.x + Math.max(...xs),
        bottom: free.y + Math.max(...ys),
      }
    })
  }

  /** The largest island in the free area. */
  private fitted(tilt: number): Pose {
    const free = this.free()
    const room = { width: free.width * AIR, height: free.height * AIR }
    const pose = { x: 0, z: 0, distance: 0, tilt, lens: 1 }
    let near = 4
    let far = 120
    for (let i = 0; i < 18; i++) {
      pose.distance = (near + far) / 2
      let box = this.box(pose)
      // Its middle on the screen is not its middle on the table: the near side looks larger.
      for (let j = 0; j < 3; j++) {
        pose.z += ((box.top + box.bottom) / 2 / this.focal) * pose.distance * Math.sin(tilt)
        box = this.box(pose)
      }
      const fits = box.half * 2 <= room.width && box.bottom - box.top <= room.height
      if (fits) far = pose.distance
      else near = pose.distance
    }
    return { ...pose, distance: far }
  }

  private box(pose: Pose) {
    const seen = this.outline.map(point => this.project(point, pose))
    return {
      half: Math.max(...seen.map(({ x }) => Math.abs(x))),
      top: Math.min(...seen.map(({ y }) => y)),
      bottom: Math.max(...seen.map(({ y }) => y)),
    }
  }

  private closest(fit: Pose) {
    const w = Math.max(CLOSEST, this.neededW, (this.focal * HEX_WIDTH * 1.6) / fit.distance)
    return Math.min(fit.distance, (this.focal * HEX_WIDTH) / w)
  }

  private clamp(pose: Pose): Pose {
    const tilt = between(TILT.least, pose.tilt, TILT.most)
    const fit = this.fit(tilt)
    const distance = between(this.closest(fit), pose.distance, fit.distance)
    // Centred when all of it is in view, and free to its edges soon after.
    const slack = Math.min(1, (1 - distance / fit.distance) * 1.8)
    return {
      x: between(fit.x - REACH.x * slack, pose.x, fit.x + REACH.x * slack),
      z: between(fit.z - REACH.z * slack, pose.z, fit.z + REACH.z * slack),
      distance,
      tilt,
      lens: 1,
    }
  }

  /** The same pose from another distance, with the same point of the table under `at`. */
  private zoomed(pose: Pose, distance: number, at: Point): Pose {
    const before = this.ground(at, pose)
    const next = { ...pose, distance }
    const after = this.ground(at, next)
    return { ...next, x: pose.x + before.x - after.x, z: pose.z + before.z - after.z }
  }

  // ---- Fingers ----

  hold() {
    this.stand()
    this.stop()
    this.isHeld = true
  }

  /** Moves the held table by a distance, and by a factor around a point. */
  drag(dx: number, dy: number, factor: number, at: Point) {
    if (!this.isHeld) return
    const from = this.ground({ x: at.x - dx, y: at.y - dy })
    const to = this.ground(at)
    const moved = { ...this.pose, x: this.pose.x + from.x - to.x, z: this.pose.z + from.z - to.z }
    const free = this.clamp(this.zoomed(moved, moved.distance / factor, at))
    this.origin = null
    // Past a limit the view follows the fingers a little.
    const soft = (value: number, limit: number) => limit + (value - limit) * 0.12
    this.set({ ...free, x: soft(moved.x, free.x), z: soft(moved.z, free.z) })
  }

  /** Lets go with a speed in pixels per ms. */
  release(vx: number, vy: number) {
    if (!this.isHeld) return
    this.isHeld = false
    if (Math.hypot(vx, vy) <= THROW) return this.go(this.clamp(this.pose), PACE.back)
    const free = this.free()
    const way = { x: free.x - vx * PACE.inertia, y: free.y - vy * PACE.inertia }
    this.go(this.clamp({ ...this.pose, ...this.ground(way) }), PACE.inertia)
  }

  // ---- Moves with a goal ----

  /** Zooms by a factor around a point, or around the middle. */
  zoomBy(factor: number, at: Point = this.free(), how: 'move' | 'wheel' | 'jump' = 'move') {
    this.stand()
    const from = this.goal ?? this.pose
    const fit = this.fit(from.tilt)
    const distance = between(this.closest(fit), from.distance / factor, fit.distance)
    this.origin = null
    this.go(this.clamp(this.zoomed(from, distance, at)), how === 'jump' ? 0 : PACE[how])
  }

  panBy(dx: number, dy: number) {
    this.stand()
    const free = this.free()
    const from = this.goal ?? this.pose
    const to = this.ground({ x: free.x + dx, y: free.y + dy }, from)
    this.origin = null
    this.go(this.clamp({ ...from, ...to }), 0)
  }

  /** Leans the view: more degrees look down more steeply. The whole island stays in view if it was. */
  tiltBy(degrees: number) {
    this.stand()
    const from = this.goal ?? this.pose
    const tilt = between(TILT.least, from.tilt + degrees * DEGREE, TILT.most)
    this.origin = null
    const next = this.status.fitted ? this.fit(tilt) : this.clamp({ ...from, tilt })
    if (this.isHeld) this.set(next)
    else this.go(next, PACE.wheel)
  }

  showAll(jump = false) {
    this.stand()
    this.origin = null
    this.go(this.fit((this.goal ?? this.pose).tilt), jump ? 0 : PACE.move)
  }

  /** Comes closer around a point of the table. `comeBack` undoes it. */
  approach(spot: Spot, w: number) {
    this.stand()
    const from = this.goal ?? this.pose
    const distance = (this.focal * HEX_WIDTH) / w
    if (from.distance <= distance) return
    const origin = this.origin ?? { ...from, fitted: this.status.fitted }
    // It stays under the finger, but clear of the edge of the screen and of the zoom buttons.
    const free = this.free()
    const at = this.toScreen(spot)
    const room = { x: Math.max(0, free.width / 2 - 72), y: Math.max(0, free.height / 2 - 48) }
    const clear = {
      x: free.x + between(-room.x, at.x - free.x, room.x),
      y: free.y + between(-room.y, at.y - free.y, room.y),
    }
    const next = { ...from, distance }
    const under = this.ground(clear, next)
    this.go(
      this.clamp({ ...next, x: next.x + spot.x - under.x, z: next.z + spot.z - under.z }),
      PACE.move
    )
    this.origin = origin
  }

  /** Returns from `approach`, unless the player has moved the board since. */
  comeBack() {
    if (!this.origin) return
    const { fitted, ...pose } = this.origin
    this.go(fitted ? this.fit(pose.tilt) : this.clamp(pose), PACE.move)
    this.origin = null
  }

  /** Brings a point into the free area at once, and out from under the zoom buttons. */
  reveal(spot: Spot) {
    this.stand()
    const free = this.free()
    const past = (value: number, middle: number, size: number) => {
      const room = Math.max(0, size / 2 - 48)
      return value - middle - between(-room, value - middle, room)
    }
    // Far places move less on the screen than the middle does, so one step can fall short.
    for (let step = 0; step < 6; step++) {
      const at = this.toScreen(spot)
      let dx = past(at.x, free.x, free.width)
      let dy = past(at.y, free.y, free.height)
      const ring = Math.min(RING * at.w, free.width / 4, free.height / 4)
      const over = {
        x: at.x - dx + ring - (this.size.width - this.insets.right - CONTROLS.width),
        y: at.y - dy + ring - (this.size.height - this.insets.bottom - CONTROLS.height),
      }
      if (over.x > 0 && over.y > 0) {
        // The shorter way out, and then the other one: the table ends somewhere.
        if (over.x < over.y === (step % 2 === 0)) dx += over.x
        else dy += over.y
      }
      if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) return
      this.panBy(dx, dy)
    }
  }

  private go(goal: Pose, pace: number) {
    this.isHeld = false
    if (pace === 0 || reducedMotion()) {
      this.stop()
      this.set(goal)
      return
    }
    this.goal = goal
    this.pace = pace
    this.report()
    if (this.frame) return
    this.last = performance.now()
    this.frame = requestAnimationFrame(this.step)
  }

  private step = (now: number) => {
    const { goal, pose } = this
    if (!goal) return
    const rest = Math.exp(-Math.min(64, Math.max(0, now - this.last)) / this.pace)
    this.last = now
    const distance = goal.distance * (pose.distance / goal.distance) ** rest
    // Linear in the distance: a zoom keeps its fixed point still on the whole way.
    const way = goal.distance - pose.distance
    const share = Math.abs(way) < 1e-4 ? 1 - rest : (distance - pose.distance) / way
    const next = {
      x: pose.x + (goal.x - pose.x) * share,
      z: pose.z + (goal.z - pose.z) * share,
      distance,
      tilt: goal.tilt + (pose.tilt - goal.tilt) * rest,
      lens: 1,
    }
    const left = Math.max(
      Math.abs(goal.x - next.x),
      Math.abs(goal.z - next.z),
      Math.abs(goal.distance - distance) / 4,
      Math.abs(goal.tilt - next.tilt) * 4
    )
    if ((left * this.focal) / distance < 0.3) {
      this.stop()
      this.set(goal)
      return
    }
    this.set(next)
    this.frame = requestAnimationFrame(this.step)
  }

  private set(pose: Pose) {
    this.pose = pose
    for (const listener of this.moveListeners) listener()
    this.report()
  }

  private report() {
    if (!this.size.width) return
    const { distance, tilt } = this.goal ?? this.restPose
    const fit = this.fit(tilt)
    const fitted = distance >= fit.distance * 0.99
    const closest = distance <= this.closest(fit) * 1.01
    if (fitted === this.status.fitted && closest === this.status.closest) return
    this.status = { fitted, closest, density: null }
    for (const listener of this.statusListeners) listener()
  }
}
