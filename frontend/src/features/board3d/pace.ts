/**
 * Draws the table at the pace of the device, so that the page always answers. A graphics card, or a
 * processor that stands in for one, takes its work in a queue: whoever adds to it without looking
 * freezes the whole tab. So there are never more than two unfinished frames, materials are compiled
 * and pictures are sent before a frame needs them, one after the other, and each frame has its time.
 */
import { createContext } from 'react'
import type { RootState } from '@react-three/fiber'
import type { Texture, WebGLRenderer } from 'three'

/** Unfinished frames at most: a second one keeps a fast card busy, once this one is known to be. */
const QUEUE = { trial: 1, settled: 2 }

/** The first picture has this many times fewer pixels each way. */
const FIRST = 4

const contextOf = (gl: WebGLRenderer) => gl.getContext() as WebGL2RenderingContext

export class Pace {
  private waiting: { sync: WebGLSync; start: number }[] = []
  private timer: ReturnType<typeof setTimeout> | undefined
  /** Somebody asked for a frame that could not be drawn yet. */
  private isMissed = false
  private isReady = false
  private readyAt = 0
  private preparing = 0
  private hasDrawn = false
  /** A picture with all its pixels is on the screen. */
  private isWhole = false
  /** Pictures for the card, one after the other. Nothing is drawn before those that are waiting. */
  private sending = Promise.resolve()
  private settled = false
  private isClosed = false
  /** Of the canvas, while the first picture has fewer. */
  private pixels: number | null = null
  private frameListeners = new Set<(ms: number) => void>()
  private listeners = new Set<() => void>()

  // ---- For React: useSyncExternalStore ----

  subscribe = (listener: () => void) => {
    this.listeners.add(listener)
    return () => void this.listeners.delete(listener)
  }
  /** There is a picture on the screen: not the first one, which is only a trial. */
  hasPicture = () => this.isWhole
  /** The first frames went well: now everything that is only beautiful may come too. */
  isSettled = () => this.settled

  settle() {
    if (this.settled) return
    this.settled = true
    this.listeners.forEach(listener => listener())
  }

  /** Calls back with the time of each finished frame, in ms. */
  onFrame(listener: (ms: number) => void) {
    this.frameListeners.add(listener)
    return () => void this.frameListeners.delete(listener)
  }

  // ---- Drawing ----

  /** For the one `useFrame` that draws. */
  draw(state: RootState) {
    if (!this.isReady || !this.hasRoom()) {
      this.isMissed = true
      return
    }
    const { gl, scene, camera } = state
    const start = performance.now()
    // The first picture is a small one and has no shadows: who cannot draw it finds out cheaply.
    if (!this.hasDrawn) {
      this.pixels ??= gl.getPixelRatio()
      gl.setPixelRatio(this.pixels / FIRST)
      gl.shadowMap.needsUpdate = false
    }
    gl.render(scene, camera)
    const context = contextOf(gl)
    const sync = context.fenceSync(context.SYNC_GPU_COMMANDS_COMPLETE, 0)
    context.flush()
    if (!sync) return // The context is lost.
    this.waiting.push({ sync, start })
    clearTimeout(this.timer)
    this.look(state)
  }

  /** Whether the oldest frame is finished. It only asks, and never waits for the card. */
  private look = (state: RootState) => {
    if (this.isClosed) return
    const context = contextOf(state.gl)
    while (this.waiting.length > 0) {
      const { sync, start } = this.waiting[0]
      const ms = performance.now() - start
      if (context.clientWaitSync(sync, 0, 0) === context.TIMEOUT_EXPIRED) {
        this.timer = setTimeout(() => this.look(state), ms < 60 ? 4 : 30)
        break
      }
      context.deleteSync(sync)
      this.waiting.shift()
      if (!this.hasDrawn) {
        this.hasDrawn = true
        state.gl.setPixelRatio(this.pixels ?? 1)
        state.gl.shadowMap.needsUpdate = true
        this.isMissed = true
      } else if (!this.isWhole) {
        this.isWhole = true
        this.listeners.forEach(listener => listener())
      }
      this.frameListeners.forEach(listener => listener(ms))
    }
    this.catchUp(state)
  }

  private hasRoom = () => this.waiting.length < (this.settled ? QUEUE.settled : QUEUE.trial)

  private catchUp(state: RootState) {
    if (!this.isMissed || !this.isReady || !this.hasRoom()) return
    this.isMissed = false
    state.invalidate()
  }

  // ---- Getting ready ----

  /** Something new is in the scene. Its materials are compiled beside the page, then drawing goes on. */
  prepare(state: RootState) {
    const turn = ++this.preparing
    this.isReady = false
    this.isMissed = true
    // All that changes in the same moment is prepared together.
    queueMicrotask(async () => {
      if (turn !== this.preparing || this.isClosed) return
      await this.sending
      if (turn !== this.preparing || this.isClosed) return
      await state.gl.compileAsync(state.scene, state.camera)
      // Drawing asks the driver questions, and it answers only when all work before is done. So the
      // page would wait here, unless nothing is left to wait for.
      await this.finished(state.gl)
      if (turn !== this.preparing || this.isClosed) return
      this.isReady = true
      this.readyAt = performance.now()
      this.catchUp(state)
    })
  }

  /** Everything in the scene can be drawn, and nothing was added for this long, in ms. */
  isCalm = (ms: number) => this.isReady && performance.now() - this.readyAt > ms

  /** Sends pictures to the card one by one, and lets the page breathe after each. */
  send(gl: WebGLRenderer, textures: Iterable<Texture>): Promise<void> {
    return (this.sending = this.sending.then(async () => {
      for (const texture of textures) {
        if (this.isClosed) return
        gl.initTexture(texture)
        await this.finished(gl)
      }
    }))
  }

  private async finished(gl: WebGLRenderer) {
    const context = contextOf(gl)
    const sync = context.fenceSync(context.SYNC_GPU_COMMANDS_COMPLETE, 0)
    if (!sync) return
    context.flush()
    do await new Promise(resolve => setTimeout(resolve, 8))
    while (!this.isClosed && context.clientWaitSync(sync, 0, 0) === context.TIMEOUT_EXPIRED)
    context.deleteSync(sync)
  }

  /** A new canvas: everything starts again. */
  open() {
    this.isClosed = this.isMissed = this.hasDrawn = this.isWhole = this.settled = false
    this.sending = Promise.resolve()
    this.pixels = null
    this.listeners.forEach(listener => listener())
  }

  close() {
    this.isClosed = true
    this.isReady = false
    this.waiting = []
    clearTimeout(this.timer)
  }
}

/** For everything inside the canvas. */
export const PaceContext = createContext(new Pace())
