/** Plays the script in the rules engine of the browser. No React here. */
import type { GameEvent, Move, Seat, SeatView, State } from '@/lib/engine/contract'
import type { Engine } from '@/lib/engine/engine'
import { applyMove, newGame, viewOf } from '@/lib/engine/local-game'
import type { GameStep } from '@/lib/socket/hooks'
import type { LoggedMove } from '@/lib/socket/machine'
import { BOARD_RANDOM, OPENING, STEPS, YOU, type Event, type Step } from './script'

/** The game at one moment. Never changed in place, so an old one can be shown again. */
export interface Scene {
  state: State
  view: SeatView
  log: LoggedMove[]
}

/** Eight bytes that nothing depends on. */
const ANY = '0'.repeat(16)

function lookAt(engine: Engine, state: State): SeatView {
  const seen = viewOf(engine, state, { type: 'seat', seat: YOU })
  if (seen.type !== 'ok' || seen.view.type !== 'seat') throw new Error('tutorial: no view')
  return seen.view
}

/** The scene after a move, or null when the rules do not allow it. */
export function play(
  engine: Engine,
  { state, log }: Scene,
  seat: Seat,
  move: Move,
  random = ANY
): Scene | null {
  const done = applyMove(engine, state, seat, move, random)
  if (done.type !== 'ok') return null
  const events = done.deliveries.flatMap((delivery): GameEvent[] =>
    delivery.type === 'seat' && delivery.seat === YOU ? delivery.events : []
  )
  const seq = (log.at(-1)?.seq ?? 0) + 1
  return {
    state: done.state,
    view: lookAt(engine, done.state),
    log: [...log, { seq, origin: 'player', events }],
  }
}

export function happen(engine: Engine, scene: Scene, event: Event): Scene {
  if (event.type === 'change') {
    const state = event.change(scene.state)
    return { ...scene, state, view: lookAt(engine, state) }
  }
  const next = play(engine, scene, event.seat, event.move, event.random)
  if (!next) throw new Error(`tutorial: the script cannot play ${event.move.type}`)
  return next
}

/** The last move of the scene, as the socket would tell it. */
export const stepOf = ({ log, view }: Scene): GameStep[] =>
  log.slice(-1).map(move => ({
    type: 'move',
    ...move,
    view,
    watched: document.visibilityState === 'visible',
  }))

const isPiece = ({ type }: GameEvent) =>
  type === 'road_built' || type === 'settlement_built' || type === 'city_built'

/**
 * What happens next, up to the first thing to look at. The learner's own turns in between take no
 * time: only the pieces that they put on the board are seen, all at once.
 */
export function nextBeat(engine: Engine, scene: Scene, coming: Event[]) {
  const steps: GameStep[] = []
  const pieces: GameEvent[] = []
  let after = scene
  let left = coming
  while (left.length > 0) {
    const [event, ...rest] = left
    const isRival = event.type === 'move' && event.seat !== YOU
    if (isRival && pieces.length > 0) break
    after = happen(engine, after, event)
    left = rest
    if (isRival) {
      steps.push(...stepOf(after))
      // The end of a turn is nothing to look at.
      if (event.move.type !== 'end_turn') break
    } else if (event.type === 'move') {
      pieces.push(...(after.log.at(-1)?.events.filter(isPiece) ?? []))
    }
  }
  if (pieces.length > 0) {
    // Not as moves of the player, whose pieces already stand there: these come down.
    steps.push(...stepOf(after).map(step => ({ ...step, origin: 'bot' as const, events: pieces })))
  }
  return { scene: after, left, steps }
}

/** A step played as planned, with all that follows it. */
function finish(engine: Engine, scene: Scene, { answer, random, then = [] }: Step): Scene {
  const own = answer.map((move): Event => ({ type: 'move', seat: YOU, move, random }))
  return [...own, ...then].reduce((now, event) => happen(engine, now, event), scene)
}

/** The start of each step when everything went as planned. Played once, as far as it is needed. */
export function rehearsal(engine: Engine): (index: number) => Scene {
  const created = newGame(
    engine,
    { mode: 'variable', colours: ['blue', 'red', 'white'] },
    BOARD_RANDOM
  )
  if (created.type !== 'ok') throw new Error('tutorial: no game')
  const { state } = created
  const start = { state, view: lookAt(engine, state), log: [] }
  const scenes = [OPENING.reduce((now, event) => happen(engine, now, event), start as Scene)]
  return index => {
    while (scenes.length <= index) {
      scenes.push(finish(engine, scenes[scenes.length - 1], STEPS[scenes.length - 1]))
    }
    return scenes[index]
  }
}
