import { createContext, use, useEffect, useState } from 'react'
import type { SeatView, View } from './contract'
import { loadEngine, type Engine, type EngineFailure } from './engine'
import { lookUp, type LegalLookup } from './legal-lookup'
import { refusedVersion } from './version'

export interface LegalMovesState {
  /** `none`: nobody plays from this view (a spectator, or no view yet). */
  status: 'none' | 'pending' | 'ready' | 'failed'
  /** The legal moves of exactly this view, or null. The only one to act on. */
  legal: LegalLookup | null
  /**
   * While `pending`, the answer for the last view of the same seat. It keeps a panel from
   * flickering for a frame. Never let the player click it.
   */
  previous: LegalLookup | null
  /** Why there is no answer. The game goes on: the server judges every move. */
  failure: EngineFailure['error'] | null
}

interface Answer {
  view: SeatView
  legal: LegalLookup | null
  failure: EngineFailure['error'] | null
}

/** Who says what is legal under it. Only a page for developers has another one than the rules engine. */
export const EngineContext =
  createContext<() => Promise<Pick<Engine, 'legal'> | EngineFailure>>(loadEngine)

/** The waits before the engine file is tried again, for a view that stays on screen. */
const RETRY_AFTER = [1_000, 3_000, 10_000, 30_000, 60_000]

/** Lets the browser paint the update first. A hidden tab paints nothing, so there is a limit. */
function afterPaint(): Promise<void> {
  return new Promise(resolve => {
    const limit = setTimeout(resolve, 100)
    requestAnimationFrame(() => {
      clearTimeout(limit)
      setTimeout(resolve)
    })
  })
}

/**
 * What the viewer may do now. Pass the view object as it arrived: the engine runs once for each new
 * object, after the update is on screen. `given` is only for the developer page.
 */
export function useLegalMoves(view: View | null, given?: typeof loadEngine): LegalMovesState {
  const usual = use(EngineContext)
  const load = given ?? usual
  const [answer, setAnswer] = useState<Answer | null>(null)
  const seatView = view?.type === 'seat' ? view : null

  useEffect(() => {
    if (!seatView) return
    let replaced = false
    let failures = 0
    let waiting = false
    let timer: ReturnType<typeof setTimeout> | undefined
    const run = async () => {
      clearTimeout(timer)
      waiting = false
      const [engine] = await Promise.all([load(), afterPaint()])
      if (replaced) return
      const result = 'error' in engine ? engine : engine.legal(seatView)
      if (result.type === 'ok') {
        setAnswer({ view: seatView, legal: lookUp(result.legal), failure: null })
        return
      }
      setAnswer({ view: seatView, legal: null, failure: result.error })
      const { code } = result.error
      if (code === 'unsupported_rules_version') refusedVersion(seatView.public.rules_version)
      if (code !== 'not_loaded') return
      waiting = true
      if (failures < RETRY_AFTER.length) timer = setTimeout(run, RETRY_AFTER[failures++])
    }
    const online = () => {
      failures = 0
      if (waiting) void run()
    }
    void run()
    window.addEventListener('online', online)
    return () => {
      replaced = true
      clearTimeout(timer)
      window.removeEventListener('online', online)
    }
  }, [seatView, load])

  if (!seatView) return { status: 'none', legal: null, previous: null, failure: null }
  if (answer?.view !== seatView) {
    const previous = answer?.view.seat === seatView.seat ? answer.legal : null
    return { status: 'pending', legal: null, previous, failure: null }
  }
  const { legal, failure } = answer
  return { status: legal ? 'ready' : 'failed', legal, previous: null, failure }
}
