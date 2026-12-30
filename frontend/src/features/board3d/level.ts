/**
 * How the table is drawn: the player's choice, and what this device can do. Kept in this browser,
 * like the theme.
 */
import { useSyncExternalStore } from 'react'
import {
  BOARD_VIEW_KEY,
  BOARD_VIEW_MEASURED_KEY,
  BOARD_VIEW_PATIENT_KEY,
  BOARD_VIEWS,
  type BoardView,
} from '@/types/board-view'

export type Level = 'high' | 'medium' | 'low'
/** The painted board without 3D: features/board. */
export type Drawn = Level | 'flat'

interface Look {
  /** Pixels of the canvas for each CSS pixel, at most. */
  pixels: number
  /** Side of the shadow map, or 0 for no shadows. */
  shadows: number
  antialias: boolean
}
export const LOOKS: Record<Level, Look> = {
  high: { pixels: 2, shadows: 2048, antialias: true },
  medium: { pixels: 1.5, shadows: 1024, antialias: true },
  low: { pixels: 1.5, shadows: 0, antialias: false },
}

/** Milliseconds for one frame below which a level is comfortable. */
const COMFORT = { high: 9, medium: 24, low: 60 }

/**
 * When a 3D table began that has not shown a good picture yet. If a page finds it, the one before
 * froze: its player had to reload or close it.
 */
const BEGUN_KEY = 'board-view.begun'
/** Who leaves earlier than this did not wait for a frozen page. In ms. */
const FROZEN = 4000

interface State {
  choice: BoardView
  /** What automatic means here. Null until the first look at the device. */
  measured: Drawn | null
  /** It broke in this visit: the flat board, whatever the choice, until the player chooses again. */
  failed: boolean
  /** The page before froze, and the player does not know yet why the view is another. */
  hasFrozen: boolean
}

const isView = (value: unknown): value is BoardView => BOARD_VIEWS.some(view => view === value)

let state: State | null = null
const listeners = new Set<() => void>()

function read(): State {
  if (state) return state
  let choice: BoardView = 'auto'
  let measured: Drawn | null = null
  let hasFrozen = false
  try {
    const begun = Number(localStorage.getItem(BEGUN_KEY))
    // A younger one can be another tab that starts right now.
    if (begun && Date.now() - begun > FROZEN) {
      hasFrozen = true
      localStorage.removeItem(BEGUN_KEY)
      localStorage.removeItem(BOARD_VIEW_KEY)
      localStorage.setItem(BOARD_VIEW_MEASURED_KEY, JSON.stringify({ card: null, drawn: 'flat' }))
    }
    const kept = localStorage.getItem(BOARD_VIEW_KEY)
    if (isView(kept)) choice = kept
    // Only automatic needs the measurement, and to compare the card is to start it: who chose the
    // flat board must not pay for that. Going back to automatic measures again.
    const last =
      choice !== 'auto'
        ? null
        : (JSON.parse(localStorage.getItem(BOARD_VIEW_MEASURED_KEY) ?? 'null') as {
            card: string | null
            drawn: Drawn
          } | null)
    // Without a name it is for every card: even asking for it can freeze the page.
    if (last && (last.card === null || last.card === graphicsCard())) measured = last.drawn
  } catch {
    // Storage can be blocked: then every visit measures again.
  }
  state = { choice, measured, failed: false, hasFrozen }
  return state
}

function change(next: Partial<State>) {
  state = { ...read(), ...next }
  listeners.forEach(notify => notify())
}

function subscribe(notify: () => void) {
  listeners.add(notify)
  return () => void listeners.delete(notify)
}

let card: string | null | undefined

/** The name of the card, or null when this browser cannot draw in 3D with it. */
function graphicsCard(): string | null {
  if (card !== undefined) return card
  const canvas = document.createElement('canvas')
  const gl = canvas.getContext('webgl2')
  if (!gl) return (card = null)
  const info = gl.getExtension('WEBGL_debug_renderer_info')
  card = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER))
  gl.getExtension('WEBGL_lose_context')?.loseContext()
  return card
}

/** The processor draws, because there is no card or no driver: too slow to be a pleasure. */
const isSoftware = (name: string) =>
  /swiftshader|llvmpipe|softpipe|software|basic render/i.test(name)

/** No graphics card draws here. */
export const drawsWithProcessor = () => isSoftware(graphicsCard() ?? '')

function drawn({ choice, measured, failed }: State): Drawn {
  if (failed || choice === 'flat') return 'flat'
  if (choice === 'auto' && measured === 'flat') return 'flat'
  const name = graphicsCard()
  if (name === null) return 'flat'
  // The processor would freeze the page with more than the least.
  if (choice !== 'auto') return isSoftware(name) && !isPatient() ? 'low' : choice
  return measured ?? (isSoftware(name) ? 'flat' : 'medium')
}

export function setBoardView(choice: BoardView) {
  try {
    localStorage.setItem(BOARD_VIEW_KEY, choice)
    if (choice === 'auto') localStorage.removeItem(BOARD_VIEW_MEASURED_KEY)
  } catch {
    // The choice then lasts until the page is reloaded.
  }
  change({ choice, failed: false, ...(choice === 'auto' && { measured: null }) })
}

/** The choice of the player, and how the board is drawn because of it. */
export function useBoardView(): { choice: BoardView; drawn: Drawn } {
  const now = useSyncExternalStore(subscribe, read, () => null)
  return now ? { choice: now.choice, drawn: drawn(now) } : { choice: 'auto', drawn: 'flat' }
}

/** Whether somebody has to measure this device: only for the automatic choice, and once. */
export const needsMeasure = () => read().choice === 'auto' && read().measured === null

function keep(next: Drawn) {
  try {
    localStorage.setItem(
      BOARD_VIEW_MEASURED_KEY,
      JSON.stringify({ card: graphicsCard(), drawn: next })
    )
  } catch {
    // Measured again in the next visit.
  }
  change({ measured: next })
}

/** Takes the time of one frame, measured in the medium level. */
export function takeMeasure(ms: number) {
  if (!needsMeasure()) return
  if (ms <= COMFORT.high) keep('high')
  else if (ms <= COMFORT.medium) keep('medium')
  else keep(ms <= COMFORT.low ? 'low' : 'flat')
}

const below = (level: Level): Drawn =>
  level === 'high' ? 'medium' : level === 'medium' ? 'low' : 'flat'

/** Moving the table was slow for a while: one level less, if the choice is automatic. */
export function stepDown(from: Level): boolean {
  if (read().choice !== 'auto') return false
  keep(below(from))
  return true
}

// ---- A table that freezes ----

const forget = (key: string) => {
  try {
    localStorage.removeItem(key)
  } catch {
    // It was never written either.
  }
}

/** Right before the first work for the graphics card. Returns what to do when the table goes away. */
export function beginDrawing(): () => void {
  const start = Date.now()
  try {
    localStorage.setItem(BEGUN_KEY, String(start))
  } catch {
    // Then only this visit is protected.
  }
  // A page that still answers says goodbye. A frozen one cannot.
  const leave = () => {
    if (Date.now() - start < FROZEN) forget(BEGUN_KEY)
  }
  window.addEventListener('pagehide', leave)
  return () => {
    window.removeEventListener('pagehide', leave)
    forget(BEGUN_KEY)
  }
}

/** A good picture is on the screen. */
export const drewWell = () => forget(BEGUN_KEY)

/** For who has to wait for a slow picture: see types/board-view.ts. */
export function isPatient(): boolean {
  try {
    return localStorage.getItem(BOARD_VIEW_PATIENT_KEY) !== null
  } catch {
    return false
  }
}

/** Above this many ms for one frame, the next level would not help either. */
const HOPELESS = 3000

/**
 * The first frames of this level took too long. Also when the player chose it: a choice that freezes
 * the page is not kept.
 */
export function abandon(level: Level, ms: number) {
  forget(BEGUN_KEY)
  forget(BOARD_VIEW_KEY)
  change({ choice: 'auto' })
  keep(ms >= HOPELESS ? 'flat' : below(level))
}

/** True once, after a page that froze. */
export function takeFrozenNote(): boolean {
  const { hasFrozen } = read()
  if (hasFrozen) change({ hasFrozen: false })
  return hasFrozen
}

/** The 3D view cannot go on: the flat board takes its place. */
export const giveUp = () => change({ failed: true })
