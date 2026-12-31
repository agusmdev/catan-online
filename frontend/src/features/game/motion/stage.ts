import type { BoardHandle } from '@/features/board/Board'
import type { Point } from '@/features/board/geometry'
import { quietly, storyOf, type Anchor } from '@/features/board3d/motion/story'
import type { Seat } from '@/lib/engine/contract'
import { getSocketState } from '@/lib/socket/client'
import type { GameStep } from '@/lib/socket/hooks'
import { flatCues, quietCues, tableCues } from '../sound/cues'
import { sounds, type Cue } from '../sound/player'
import { scenesOf, toldBy, type Scene, type Spot } from './scenes'

export type Shown = Scene & { id: number }

/** What is left of the old scenes ends in this time when a new move comes, in ms. */
const SOON = 150
/** The longest that anything of a move stays on the 3D table, whatever happens, in ms. */
const LIMIT = { move: 4500, victory: 8000 }
/** After a tap or a key nothing stays longer than this, also when no frame is drawn meanwhile, in ms. */
const LEFT = 400
/** The panels wait no longer than this for the dice, also when no frame is drawn, in ms. */
const UNREAD = 1500
/** Never more elements than this. Older cards go first. */
const MOST = 30

export const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

/** Of several copies of a player, the one that this layout shows. */
function visible(elements: Iterable<Element>): DOMRect | null {
  for (const element of elements) {
    const box = element.getBoundingClientRect()
    if (box.width > 0 && box.height > 0) return box
  }
  return null
}

/**
 * The scenes on screen now. It lives outside React and beside the game: the table always shows the
 * newest state, and a scene only plays over it. So a scene can be cut short at any moment.
 */
export class Stage {
  private shown: readonly Shown[] = []
  /** What moves for each scene, also outside the layer: the dice of the screen, pieces, panels. */
  private started = new Map<number, Animation[]>()
  private isThrown = false
  private unread: ReturnType<typeof setTimeout> | undefined
  /** When the last step can be understood, in ms from its start, and who waits for that: told(). */
  private toldAt = 0
  private telling: { end: () => void; isDue: boolean } | null = null
  private listeners = new Set<() => void>()
  private lastId = 0
  private limit: ReturnType<typeof setTimeout> | undefined
  private board: BoardHandle | null = null
  private layer: HTMLElement | null = null

  setBoard = (board: BoardHandle | null) => {
    this.board = board
  }
  setLayer = (layer: HTMLElement | null) => {
    this.layer = layer
  }

  // ---- For React: useSyncExternalStore ----

  subscribe = (listener: () => void) => {
    this.listeners.add(listener)
    return () => void this.listeners.delete(listener)
  }
  getShown = () => this.shown
  /** The end of the game is being shown: the results wait for it. */
  isCelebrating = () =>
    this.shown.some(
      scene =>
        scene.kind === 'victory' || (scene.kind === 'paper' && scene.paper.kind === 'victory')
    )

  /** The dice of the 3D table still roll: nothing else on the screen may say the result. */
  isThrowing = () => this.isThrown

  private tell() {
    this.listeners.forEach(listener => listener())
  }

  private show(shown: readonly Shown[]) {
    if (shown.length === 0 && this.shown.length === 0) return
    this.shown = shown
    this.tell()
  }

  /** The dice can be read, or nobody waits for them any more. */
  private read = () => {
    clearTimeout(this.unread)
    if (!this.isThrown) return
    this.isThrown = false
    this.tell()
    if (this.telling?.isDue) this.telling.end()
  }

  /**
   * Resolves when the step that was just performed can be understood, or when nobody waits for it
   * any more. Only a game that waits for its viewer asks: the lesson.
   */
  told(): Promise<void> {
    this.telling?.end()
    if (!this.layer || this.toldAt === 0 || reducedMotion()) return Promise.resolve()
    // An animation of nothing: it starts with the frame that the movements start with.
    const clock = this.layer.animate(null, this.toldAt)
    return new Promise(resolve => {
      const end = () => {
        clearTimeout(limit)
        clock.onfinish = null
        clock.cancel()
        this.telling = null
        resolve()
      }
      const limit = setTimeout(end, LIMIT.move)
      const telling = { end, isDue: false }
      clock.onfinish = () => {
        // The dice of the table may have started later than the clock.
        if (this.isThrown) telling.isDue = true
        else end()
      }
      this.telling = telling
    })
  }

  /** Nobody waits any more to understand the last step. */
  private endTelling() {
    this.toldAt = 0
    this.telling?.end()
  }

  // ---- Scenes ----

  /** Shows one step of the game, on the board that is on screen now: the flat one or the table. */
  perform(step: GameStep, me: Seat | null) {
    const show = this.board?.show
    this.read()
    this.endTelling()
    if (step.type === 'jump' || !step.watched) this.clear()
    else if (show) {
      const story = storyOf(step, me)
      const { acts, papers, told } = story
      this.toldAt = told
      const isStill = reducedMotion()
      if (!isStill && show.isOpen && acts.some(({ kind }) => kind === 'roll')) {
        this.isThrown = true
        this.unread = setTimeout(this.read, UNREAD)
        this.tell()
      }
      const seed = throwSeed(step.seq)
      const isRoll = acts.some(({ kind }) => kind === 'roll')
      const thrown = isRoll && show.isOpen && !isStill ? show.throwOf(seed) : null
      this.sound(
        tableCues(step.view.public.board, story, step.events, thrown, show.isFull),
        isStill
      )
      const shown = isStill ? quietly(acts) : acts
      show.play(shown, step.view.public, this.findAnchor, seed, this.read)
      this.play(
        papers
          .filter(({ kind }) => !isStill || kind !== 'card')
          .map(paper => ({ kind: 'paper', paper }))
      )
      // A device that stalls may start its animations late. The table does not wait for them.
      clearTimeout(this.limit)
      const isEnd = papers.some(({ kind }) => kind === 'victory')
      this.limit = setTimeout(() => this.clear(), isEnd ? LIMIT.victory : LIMIT.move)
    } else {
      const scenes = scenesOf(step, me)
      this.sound(flatCues(scenes, step.events), reducedMotion())
      this.toldAt = toldBy(scenes)
      this.play(scenes.filter(({ kind }) => kind !== 'card' || !reducedMotion()))
    }
    // The next throw is computed now, while nobody waits for it.
    if (show && step.view.public.phase.type === 'roll') {
      setTimeout(() => show.prepare(throwSeed(step.seq + 1)), 200)
    }
  }

  private sound(cues: Cue[], isStill: boolean) {
    sounds.perform(isStill ? quietCues(cues) : cues)
  }

  /** The board can be played on: the 3D table has drawn itself. */
  isPlayable = () => this.board !== null && (this.board.show?.isOpen ?? true)

  /** The player does something: what plays makes room. */
  leave() {
    sounds.hurry()
    this.read()
    this.endTelling()
    const show = this.board?.show
    if (!show) return this.clear()
    if (this.shown.length === 0 && !show.isPlaying) return
    show.hurry()
    this.hurry()
    // Animations only go on with a new frame, and a device that stalls draws none for seconds.
    clearTimeout(this.limit)
    this.limit = setTimeout(() => this.clear(), LEFT)
  }

  /** Shows what a move did. Whatever still plays from the moves before makes room. */
  play(scenes: Scene[]) {
    this.hurry()
    if (scenes.length === 0) return
    const hasDice = scenes.some(({ kind }) => kind === 'dice' || kind === 'drawn')
    // Several moves in one go: nobody saw the scenes of the first ones, so they never start.
    const old = this.shown.filter(
      ({ id, kind }) => this.started.has(id) && !(hasDice && kind === 'dice')
    )
    const added = scenes.map(scene => ({ ...scene, id: ++this.lastId }))
    this.show([...old, ...added].slice(-MOST))
  }

  start(id: number, animations: Animation[]) {
    this.started.set(id, animations)
  }
  forget(id: number) {
    this.started.delete(id)
  }

  end(id: number) {
    this.show(this.shown.filter(scene => scene.id !== id))
  }

  /** The table as it is, at once. */
  clear() {
    this.read()
    this.endTelling()
    clearTimeout(this.limit)
    this.board?.show?.clear()
    sounds.clear()
    this.show([])
  }

  private hurry() {
    for (const animation of [...this.started.values()].flat()) {
      if (animation.playState === 'finished') continue
      const end = Number(animation.effect?.getComputedTiming().endTime ?? 0)
      const now = Number(animation.currentTime ?? 0)
      const target = (animation.effect as KeyframeEffect | null)?.target
      if (target?.closest('[data-paper]') && now < Number(animation.effect?.getTiming().delay)) {
        // Nobody has seen it yet.
        animation.finish()
        continue
      }
      const left = end - now
      const rate = Math.max(animation.playbackRate, left / SOON)
      if (rate > animation.playbackRate) animation.updatePlaybackRate(rate)
    }
  }

  // ---- Places, in pixels of the layer ----

  private inLayer(box: DOMRect | null): (Point & { w: number; h: number }) | null {
    const layer = this.layer?.getBoundingClientRect()
    if (!box || !layer) return null
    return {
      x: box.x + box.width / 2 - layer.x,
      y: box.y + box.height / 2 - layer.y,
      w: box.width,
      h: box.height,
    }
  }

  /** The middle and the size of the first visible part of the table with this mark. */
  find(selector: string) {
    return this.inLayer(visible(this.layer?.parentElement?.querySelectorAll(selector) ?? []))
  }

  locate(spot: Spot): Point | null {
    if (spot === 'board') return this.find('[data-table=board]')
    if ('hex' in spot) {
      const layer = this.layer?.getBoundingClientRect()
      const at = this.board?.locate({ at: 'hex', id: spot.hex })
      return at && layer ? { x: at.x - layer.x, y: at.y - layer.y } : null
    }
    // Only the viewer has piles, and only a wide screen has a plate for the viewer.
    const { seat, card } = spot
    const pile = card && this.find(`[data-hand="${seat}"] [data-card="${card}"]`)
    return pile || this.find(`[data-plate="${seat}"]`) || this.find(`[data-hand="${seat}"]`)
  }

  /** The box of a player, a pile, the bank or its deck. */
  box(anchor: Anchor) {
    if ('lies' in anchor) {
      // The middle of the two dice: their sum lies beside them.
      const [one, other] = ['1', '2'].map(place =>
        this.find(`[data-table=dice] > :nth-child(${place})`)
      )
      return one && other && { ...one, x: (one.x + other.x) / 2, y: (one.y + other.y) / 2 }
    }
    if ('bank' in anchor)
      return this.find(`[data-bank="${anchor.bank}"]`) ?? this.find('[data-bank]')
    const { seat, card } = anchor
    const pile = card && this.find(`[data-hand="${seat}"] [data-card="${card}"]`)
    return pile || this.find(`[data-plate="${seat}"]`) || this.find(`[data-hand="${seat}"]`)
  }

  /** The same, as a point that is always there: what is not on screen is over the far edge. */
  spot(anchor: Anchor): Point {
    const board = this.find('[data-table=board]') ?? { x: 0, y: 0, h: 0 }
    return this.box(anchor) ?? { x: board.x, y: board.y - board.h * 0.46 }
  }

  /** In pixels of the window, for the scene. */
  private findAnchor = (anchor: Anchor) => {
    const layer = this.layer?.getBoundingClientRect()
    const box = this.box(anchor)
    return box && layer ? { x: box.x + layer.x, y: box.y + layer.y } : null
  }

  /** The part of the 3D table that no panel covers: its middle and its size. */
  free() {
    const layer = this.layer?.getBoundingClientRect()
    const free = this.board?.show?.free()
    if (!layer || !free) return null
    return { ...free, x: free.x - layer.x, y: free.y - layer.y }
  }

  /** Where the sum of the dice goes on the 3D table. */
  sumSpot(): Point | null {
    const layer = this.layer?.getBoundingClientRect()
    const spot = this.board?.show?.sumSpot()
    return spot && layer ? { x: spot.x - layer.x, y: spot.y - layer.y } : null
  }

  /** The first element of the screen with this mark that is visible. */
  element(selector: string): HTMLElement | null {
    const all = this.layer?.parentElement?.querySelectorAll<HTMLElement>(selector) ?? []
    return [...all].find(element => element.getClientRects().length > 0) ?? null
  }

  piece = (place: Parameters<BoardHandle['piece']>[0]) => this.board?.piece(place) ?? null
}

/** Everybody at the table sees the same throw: it depends on the game and the number of the move. */
function throwSeed(seq: number): number {
  let seed = 2166136261
  for (const letter of `${getSocketState().game?.game_id ?? ''} ${seq}`) {
    seed = Math.imul(seed ^ letter.charCodeAt(0), 16777619)
  }
  return seed >>> 0
}
