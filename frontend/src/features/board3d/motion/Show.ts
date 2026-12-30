import { type PerspectiveCamera, Vector3, type WebGLRenderer } from 'three'
import type { PublicView } from '@/lib/engine/contract'
import type { TableCamera } from '../camera'
import { throwFor } from '../dice/roll'
import { movementOf, type Movement } from './acts'
import type { Brush, Finder } from './Brush'
import { clamp } from './ease'
import { TIME, type Act } from './story'

/** What is left of the old movements ends in this time when something new comes, in ms. */
const SOON = 150
/** How far the eye goes along with what happens: a part of the way there, and of the distance. */
const LEAN = { aside: 0.16, closer: 0.055 }

interface Track {
  movements: Movement[]
  length: number
  ms: number
  pace: number
  isSeen: boolean
  /** Called once, when dice that were thrown can be read. */
  onRead: (() => void) | null
}

/**
 * Plays movements over the table, which always shows the newest state. It lives outside React:
 * `play` may be called at any time, also before the scene is there, and nobody waits for it.
 */
export class Show {
  private tracks: Track[] = []
  private brush: Brush | null = null
  private wake: () => void = () => undefined
  /** Something moved in the last frame: one more has to show the table without it. */
  private isPainted = false
  private last = 0
  private frame: HTMLElement | null = null
  /** The player chooses something or moves the table: the eye stays where they put it. */
  private isBusy = false
  private ease = 0

  constructor(private camera: TableCamera) {}

  setFrame(frame: HTMLElement | null) {
    this.frame = frame
    this.brush?.setFrame(frame)
  }
  setBusy(isBusy: boolean) {
    this.isBusy = isBusy
  }

  /** The scene is there. Returns the function that takes it away. */
  open(brush: Brush, wake: () => void) {
    this.brush = brush
    this.wake = wake
    brush.setFrame(this.frame)
    return () => {
      if (this.brush !== brush) return
      this.tracks = []
      this.brush = null
      this.wake = () => undefined
    }
  }

  /** The scene is there and can play. */
  get isOpen() {
    return this.brush !== null
  }

  get isPlaying() {
    return this.tracks.length > 0
  }

  /** Shows what a move did. `view` is the state after it, `find` tells where the panels are. */
  play(acts: Act[], view: PublicView, find: Finder, seed: number, onRead: () => void) {
    const { brush } = this
    if (!brush) return
    this.hurry()
    if (acts.length === 0) return
    brush.view = view
    brush.setFinder(find)
    const movements = acts.map(act => movementOf(act, brush, seed))
    const length = Math.max(...movements.map(movement => movement.length))
    this.tracks.push({ movements, length, ms: 0, pace: 1, isSeen: false, onRead })
    this.wake()
  }

  /** The next move, or the player, is here: whatever still plays ends in a moment. */
  hurry() {
    // Several moves in one go: nobody saw the first ones, so they never start.
    this.tracks = this.tracks.filter(({ isSeen }) => isSeen)
    for (const track of this.tracks) {
      track.pace = Math.max(track.pace, (track.length - track.ms) / SOON)
    }
    this.wake()
  }

  /** The table as it is, at once. */
  clear() {
    this.tracks = []
    this.wake()
  }

  /** The part of the scene that no panel covers, in pixels of the window. */
  free() {
    const box = this.frame?.getBoundingClientRect()
    const { x, y, width, height } = this.camera.freeArea()
    return { x: x + (box?.x ?? 0), y: y + (box?.y ?? 0), w: width, h: height }
  }

  /** Where the sum of the dice goes, in pixels of the window. */
  sumSpot = () => this.brush?.sumSpot() ?? null

  /** The throw of the next move takes long to compute the first time. Call it when nobody waits. */
  prepare = (seed: number) => void throwFor(seed)

  /** For the sounds: when the dice of this throw knock, and whether a road is laid plank by plank. */
  throwOf = throwFor
  get isFull() {
    return this.brush?.isFull ?? false
  }

  /** Before each frame. */
  update(gl: WebGLRenderer, eye: PerspectiveCamera, isNight: boolean) {
    const { brush } = this
    if (!brush) return
    const now = performance.now()
    // The first frame after a rest starts at 0, however long the table stood still.
    const passed = this.isPainted ? now - this.last : 0
    this.last = now
    if (this.tracks.length === 0 && !this.isPainted) return
    this.isPainted = false
    brush.isNight = isNight
    brush.begin(Math.min(0.1, passed / 1000))
    for (const track of this.tracks) {
      if (track.isSeen) track.ms += passed * track.pace
      track.isSeen = true
      if (track.ms >= TIME.diceRest) {
        track.onRead?.()
        track.onRead = null
      }
      if (track.ms >= track.length) continue
      this.isPainted = true
      track.movements.forEach(({ length, draw }) => {
        if (track.ms < length) draw(track.ms)
      })
    }
    this.tracks = this.tracks.filter(({ ms, length }) => ms < length)
    brush.flush(gl, eye)
    const mayLean = !this.isBusy && !this.camera.isMoving
    this.ease = clamp(this.ease + ((mayLean ? 1 : -1) * passed) / 140)
    if (this.isPainted) this.wake()
  }

  /** After the camera of the table has set the eye. */
  look(eye: PerspectiveCamera) {
    const { brush } = this
    if (!brush || !this.isPlaying) return
    const { film, lean } = brush
    const [x, , z] = this.camera.lens().target
    if (film) {
      const { at, distance, tilt, yaw, weight } = film
      const flat = Math.cos(tilt) * distance
      goal.set(
        at.x + Math.sin(yaw) * flat,
        at.y + Math.sin(tilt) * distance,
        at.z + Math.cos(yaw) * flat
      )
      eye.position.lerp(goal, weight)
      eye.lookAt(aim.set(x, 0, z).lerp(at, weight))
    } else if (lean) {
      const weight = lean.weight * this.ease
      const dx = (lean.x - x) * LEAN.aside * weight
      const dz = (lean.z - z) * LEAN.aside * weight
      aim.set(x + dx, 0, z + dz)
      eye.position.x += dx
      eye.position.z += dz
      eye.position.lerp(aim, LEAN.closer * weight)
    }
  }
}
const goal = new Vector3()
const aim = new Vector3()
