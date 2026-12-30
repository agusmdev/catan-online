import { BOARD_ART, densityFor, sprite, type Density } from '@/lib/art'
import type { Bounds, Point } from './geometry'
import { findRoom } from './room'
import { UNIT } from './Sprite'

/** What the board shows: the point in the middle of the free area, and the size of a hexagon. */
export interface CameraView extends Point {
  /** Width of a hexagon on screen, in CSS pixels. */
  w: number
}

/** Room that panels cover, in CSS pixels from each side of the board. */
export interface Insets {
  top?: number
  right?: number
  bottom?: number
  left?: number
  /** What else lies over the board, but not along a whole side: see room.ts. */
  things?: readonly Bounds[]
}

/** The part of the camera that React renders. */
export interface CameraStatus {
  /** The whole island is in view. */
  fitted: boolean
  /** It cannot come closer. */
  closest: boolean
  /** Files sharp enough for the closest view so far, or null before the first layout. */
  density: Density | null
}

/** The painted page under the island. */
export function pageBounds(name: 'board/page' | 'board/page-large'): Bounds {
  const [left, top, right, bottom] = sprite(name, '1x').box
  return { left, top, right, bottom }
}
/** A 2x file has 320 pixels for a hexagon. A little more still looks sharp. */
const SHARPEST = 400
/** How fast the camera closes in on its goal, as a time constant in ms. */
const PACE = { wheel: 50, move: 80, back: 100, inertia: 325 }
/** How much of a pull past the limits shows. */
const RUBBER = 0.5
/** What the zoom buttons cover in the bottom right corner, in CSS pixels: see ZoomControls. */
export const CONTROLS = { width: 56, height: 160 }
/** From the middle of a place to the edge of its focus ring, in W. */
export const RING = 0.36
/** Pixels per ms below which a release is not a throw. */
const THROW = 0.08

const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches
const between = (low: number, value: number, high: number) => Math.min(high, Math.max(low, value))

/**
 * Moves the world element. It lives outside React: a gesture writes one transform for each frame
 * and renders nothing. React hears of it only when `status` changes.
 */
export class Camera {
  private world: HTMLElement | null = null
  private view: CameraView = { x: 0, y: 0, w: UNIT }
  private page = pageBounds('board/page')
  /** Where the camera is going, or null at rest or under a finger. */
  private goal: CameraView | null = null
  /** Where the fingers have put the camera, before the limits soften it. */
  private held: CameraView | null = null
  /** The view to return to after `approach`. A gesture of the player's own forgets it. */
  private origin: (CameraView & { fitted: boolean }) | null = null
  private pace = PACE.move
  private frame = 0
  private last = 0
  private size = { width: 0, height: 0 }
  private insets = { top: 0, right: 0, bottom: 0, left: 0 }
  private limits: Bounds = this.page
  private fit: CameraView = this.view
  private maxW = SHARPEST
  /** The closest view has to separate the offered targets, however small the screen. */
  private neededW = 0
  private status: CameraStatus = { fitted: true, closest: false, density: null }
  private statusListeners = new Set<() => void>()
  private moveListeners = new Set<() => void>()

  attach(world: HTMLElement) {
    this.world = world
    return () => {
      this.stop()
      this.world = null
    }
  }

  // ---- For React: useSyncExternalStore ----

  subscribe = (listener: () => void) => {
    this.statusListeners.add(listener)
    return () => void this.statusListeners.delete(listener)
  }
  getStatus = () => this.status

  /** Calls back after every change of the view, once for each frame at most. */
  onMove = (listener: () => void) => {
    this.moveListeners.add(listener)
    return () => void this.moveListeners.delete(listener)
  }

  // ---- Layout ----

  /**
   * The size of the board on screen, the part of the world that has to be reachable, and the parts of
   * it that nothing may cover.
   */
  layout(
    size: { width: number; height: number },
    insets: Insets,
    island: Bounds,
    parts: Bounds[] = [],
    page: Bounds = this.page
  ) {
    if (!size.width || !size.height) return
    this.page = page
    const { top = 0, right = 0, bottom = 0, left = 0 } = insets
    // A panel came or went over a board that is already on screen.
    const isPanel =
      this.status.density !== null &&
      size.width === this.size.width &&
      size.height === this.size.height
    const before = this.free()
    this.size = size
    this.insets = { top, right, bottom, left }
    const free = this.free()
    if (isPanel) {
      // The free part has another middle: what is on screen stays there, and glides from it.
      const { x, y, w } = this.view
      this.view = { x: x + (free.x - before.x) / w, y: y + (free.y - before.y) / w, w }
    }
    const fitting = (box: Bounds) =>
      Math.min(free.width / (box.right - box.left), free.height / (box.bottom - box.top))
    // The whole page if it stays large enough, or else the island with its ports.
    this.limits = fitting(this.page) >= BOARD_ART.fit.wholePageMinW ? this.page : island
    const w = fitting(this.limits)
    const x = (this.limits.left + this.limits.right) / 2
    const y = (this.limits.top + this.limits.bottom) / 2
    const between = { left, top, right: size.width - right, bottom: size.height - bottom }
    const room = findRoom(insets.things ?? [], between, ({ size, dx, dy }) =>
      parts.map(part => ({
        left: free.x + dx + (part.left - x) * w * size,
        top: free.y + dy + (part.top - y) * w * size,
        right: free.x + dx + (part.right - x) * w * size,
        bottom: free.y + dy + (part.bottom - y) * w * size,
      }))
    )
    const fitted = w * room.size
    this.fit = { x: x - room.dx / fitted, y: y - room.dy / fitted, w: fitted }
    this.updateMax()
    // A panel that opens or a turned phone must not cut a move short: it only changes its goal.
    const follow = (view: CameraView) => (this.status.fitted ? this.fit : this.clamp(view))
    if (this.goal) this.goal = follow(this.goal)
    if (this.goal || this.held) {
      this.set(this.view)
      return
    }
    if (isPanel) {
      this.go(follow(this.view), PACE.move)
      return
    }
    this.set(follow(this.view))
    this.rest()
  }

  /** Lets the player come close enough for hexagons of this width. */
  allow(w: number) {
    this.neededW = w
    this.updateMax()
  }

  private updateMax() {
    this.maxW = Math.max(SHARPEST / window.devicePixelRatio, this.fit.w * 1.6, this.neededW)
  }

  /** The part of the board that no panel covers. */
  private free() {
    const { top, right, bottom, left } = this.insets
    return {
      width: Math.max(1, this.size.width - left - right),
      height: Math.max(1, this.size.height - top - bottom),
      x: (this.size.width + left - right) / 2,
      y: (this.size.height + top - bottom) / 2,
    }
  }

  // ---- Coordinates: CSS pixels from the top left of the board element ----

  toScreen = ({ x, y }: Point): CameraView => {
    const free = this.free()
    const { view } = this
    return { x: free.x + (x - view.x) * view.w, y: free.y + (y - view.y) * view.w, w: view.w }
  }

  toBoard = ({ x, y }: Point): Point => this.under({ x, y }, this.view)

  private under({ x, y }: Point, view: CameraView): Point {
    const free = this.free()
    return { x: view.x + (x - free.x) / view.w, y: view.y + (y - free.y) / view.w }
  }

  /** The view with another width that keeps the same point of the board under `at`. */
  private zoomed(view: CameraView, w: number, at: Point): CameraView {
    const free = this.free()
    const point = this.under(at, view)
    return { x: point.x - (at.x - free.x) / w, y: point.y - (at.y - free.y) / w, w }
  }

  // ---- Limits ----

  private range(w: number) {
    const free = this.free()
    // `middle` is where all of it is seen, which the things on the table can move from the centre.
    const axis = (low: number, high: number, size: number, middle: number) => {
      const half = size / 2 / w
      if (high - low <= 2 * half) return [middle, middle]
      return [Math.min(middle, low + half), Math.max(middle, high - half)]
    }
    const { left, right, top, bottom } = this.limits
    return {
      x: axis(left, right, free.width, this.fit.x),
      y: axis(top, bottom, free.height, this.fit.y),
    }
  }

  private clamp(view: CameraView): CameraView {
    const w = between(this.fit.w, view.w, this.maxW)
    const { x, y } = this.range(w)
    return { x: between(x[0], view.x, x[1]), y: between(y[0], view.y, y[1]), w }
  }

  /** Past a limit the view follows the fingers less and less. */
  private soften(view: CameraView, at: Point): CameraView {
    const limitW = between(this.fit.w, view.w, this.maxW)
    const eased = this.zoomed(view, limitW * (view.w / limitW) ** 0.35, at)
    const { x, y } = this.range(eased.w)
    const free = this.free()
    const soft = (value: number, [low, high]: number[], size: number) => {
      const edge = between(low, value, high)
      const pulled = Math.abs(value - edge) * eased.w * RUBBER
      return edge + (Math.sign(value - edge) * (pulled / (1 + pulled / size))) / eased.w
    }
    return { x: soft(eased.x, x, free.width), y: soft(eased.y, y, free.height), w: eased.w }
  }

  // ---- Fingers ----

  /** Takes hold of the board, also while it still moves. */
  hold() {
    this.stop()
    this.held = this.view
  }

  /** Moves the held board by a distance, and by a factor around a point. */
  drag(dx: number, dy: number, factor: number, at: Point) {
    if (!this.held) return
    const { x, y, w } = this.held
    this.held = this.zoomed({ x: x - dx / w, y: y - dy / w, w }, w * factor, at)
    this.origin = null
    this.set(this.soften(this.held, at))
  }

  /** Lets go with a speed in pixels per ms. */
  release(vx: number, vy: number) {
    if (!this.held) return
    this.held = null
    const thrown = Math.hypot(vx, vy) > THROW
    const { x, y, w } = this.view
    const goal = this.clamp(
      thrown ? { x: x - (vx * PACE.inertia) / w, y: y - (vy * PACE.inertia) / w, w } : this.view
    )
    // Starting speed is distance over pace: a limit that cuts the way short also brakes sooner.
    const way = Math.hypot(goal.x - x, goal.y - y) * w
    const pace = thrown ? way / Math.hypot(vx, vy) : PACE.back
    this.go(goal, between(PACE.back, pace, PACE.inertia))
  }

  // ---- Moves with a goal ----

  /** Zooms by a factor around a point, or around the middle. */
  zoomBy(factor: number, at: Point = this.free(), how: 'move' | 'wheel' | 'jump' = 'move') {
    const from = this.goal ?? this.view
    const w = between(this.fit.w, from.w * factor, this.maxW)
    this.origin = null
    this.go(this.clamp(this.zoomed(from, w, at)), how === 'jump' ? 0 : PACE[how])
  }

  panBy(dx: number, dy: number) {
    const { x, y, w } = this.goal ?? this.view
    this.origin = null
    this.go(this.clamp({ x: x + dx / w, y: y + dy / w, w }), 0)
  }

  showAll(jump = false) {
    this.origin = null
    this.go(this.fit, jump ? 0 : PACE.move)
  }

  /** Comes closer around a point of the board. `comeBack` undoes it. */
  approach(point: Point, w: number) {
    const from = this.goal ?? this.view
    if (from.w >= w) return
    const origin = this.origin ?? { ...from, fitted: this.status.fitted }
    // It stays under the finger, but clear of the edge of the screen and of the zoom buttons.
    const free = this.free()
    const at = this.toScreen(point)
    const room = { x: Math.max(0, free.width / 2 - 72), y: Math.max(0, free.height / 2 - 48) }
    const clear = {
      x: free.x + between(-room.x, at.x - free.x, room.x),
      y: free.y + between(-room.y, at.y - free.y, room.y),
    }
    const goal = { x: point.x - (clear.x - free.x) / w, y: point.y - (clear.y - free.y) / w, w }
    this.go(this.clamp(goal), PACE.move)
    this.origin = origin
  }

  /** Returns from `approach`, unless the player has moved the board since. */
  comeBack() {
    if (!this.origin) return
    this.go(this.origin.fitted ? this.fit : this.clamp(this.origin), PACE.move)
    this.origin = null
  }

  /** Brings a place into the free area at once, and out from under the zoom buttons. */
  reveal(point: Point) {
    const free = this.free()
    const at = this.toScreen(point)
    const past = (value: number, middle: number, size: number) => {
      const room = Math.max(0, size / 2 - 48)
      return value - middle - between(-room, value - middle, room)
    }
    const dx = past(at.x, free.x, free.width)
    const dy = past(at.y, free.y, free.height)
    const { x, y, w } = this.goal ?? this.view
    const moved = (right: number, down: number) =>
      this.clamp({ x: x + (dx + right) / w, y: y + (dy + down) / w, w })
    /** How far the place is under the buttons from the left and from the top. */
    const covered = (view: CameraView) => ({
      x:
        free.x +
        (point.x - view.x) * w +
        Math.min(RING * w, free.width / 4) -
        (this.size.width - this.insets.right - CONTROLS.width),
      y:
        free.y +
        (point.y - view.y) * w +
        Math.min(RING * w, free.height / 4) -
        (this.size.height - this.insets.bottom - CONTROLS.height),
    })
    const over = covered(moved(0, 0))
    if (over.x <= 0 || over.y <= 0) {
      if (dx || dy) this.panBy(dx, dy)
      return
    }
    // The shorter way out that the edge of the board allows.
    const ways = [
      [over.x, 0],
      [0, over.y],
    ].sort((a, b) => a[0] + a[1] - b[0] - b[1])
    const isClear = ([right, down]: number[]) => {
      const left = covered(moved(right, down))
      return left.x <= 0.5 || left.y <= 0.5
    }
    const [right, down] = ways.find(isClear) ?? [over.x, over.y]
    this.panBy(dx + right, dy + down)
  }

  private go(goal: CameraView, pace: number) {
    this.held = null
    this.goal = goal
    this.pace = pace
    if (pace === 0 || reducedMotion()) {
      this.stop()
      this.set(goal)
      this.rest()
      return
    }
    this.report()
    if (this.frame) return
    this.last = performance.now()
    this.frame = requestAnimationFrame(this.step)
  }

  private step = (now: number) => {
    const { goal, view } = this
    if (!goal) return
    const rest = Math.exp(-Math.min(64, Math.max(0, now - this.last)) / this.pace)
    this.last = now
    const w = goal.w * (view.w / goal.w) ** rest
    // Linear in 1/w: a zoom keeps its fixed point still on the whole way.
    const width = 1 / goal.w - 1 / view.w
    const share = Math.abs(width) < 1e-7 ? 1 - rest : (1 / w - 1 / view.w) / width
    const next = {
      x: view.x + (goal.x - view.x) * share,
      y: view.y + (goal.y - view.y) * share,
      w,
    }
    const left = Math.max(Math.abs(goal.x - next.x), Math.abs(goal.y - next.y)) * w
    if (left < 0.3 && Math.abs(goal.w - w) < 0.05) {
      this.stop()
      this.set(goal)
      this.rest()
      return
    }
    this.set(next)
    this.frame = requestAnimationFrame(this.step)
  }

  private stop() {
    cancelAnimationFrame(this.frame)
    this.frame = 0
    this.goal = null
  }

  private set(view: CameraView) {
    this.view = view
    if (!this.world) return
    const { x, y } = this.toScreen({ x: 0, y: 0 })
    this.world.style.willChange = 'transform'
    this.world.style.transform = `translate(${x}px, ${y}px) scale(${view.w / UNIT})`
    this.world.style.visibility = 'visible'
    for (const listener of this.moveListeners) listener()
    this.report()
  }

  /** At rest the browser paints the world again at its real size, so it is sharp. */
  private rest() {
    if (this.world) this.world.style.willChange = ''
  }

  private report() {
    const { w } = this.goal ?? this.view
    const next: CameraStatus = {
      fitted: w <= this.fit.w * 1.01,
      closest: w >= this.maxW * 0.99,
      density: this.status.density === '2x' ? '2x' : densityFor(w, window.devicePixelRatio),
    }
    const { fitted, closest, density } = this.status
    if (next.fitted === fitted && next.closest === closest && next.density === density) return
    this.status = next
    for (const listener of this.statusListeners) listener()
  }
}
