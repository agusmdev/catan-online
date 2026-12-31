/**
 * Real games for the developer page /dev/construir: the rules engine plays random legal moves from
 * a seed until a moment worth looking at. No screen of the game imports it.
 */
import {
  RESOURCE_VALUES,
  type Config,
  type Move,
  type Seat,
  type SeatView,
  type State,
} from '@/lib/engine/contract'
import { applyMove, newGame, viewOf, type LocalEngine } from '@/lib/engine/local-game'

export const YOU: Seat = 0
export const MOMENTS = ['setup', 'main', 'free', 'free_one', 'free_none', 'robber'] as const
export type Moment = (typeof MOMENTS)[number]

/** Numbers from 0 to 1 that repeat for the same seed (mulberry32). */
export function randomFrom(seed: number): () => number {
  let state = seed
  return () => {
    state = (state + 0x6d2b79f5) | 0
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state)
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 2 ** 32
  }
}

const hex = (bytes: number, random: () => number) =>
  Array.from({ length: bytes }, () =>
    Math.floor(random() * 256)
      .toString(16)
      .padStart(2, '0')
  ).join('')

export function seatView(engine: LocalEngine, state: State, seat: Seat = YOU): SeatView {
  const result = viewOf(engine, state, { type: 'seat', seat })
  if (result.type !== 'ok' || result.view.type !== 'seat') throw new Error('engine: no view')
  return result.view
}

/** The state after a move, or the engine's error code. */
export function play(
  engine: LocalEngine,
  state: State,
  seat: Seat,
  move: Move,
  random: () => number
): State | string {
  const result = applyMove(engine, state, seat, move, hex(8, random))
  return result.type === 'ok' ? result.state : result.error.code
}

export function movesOf(engine: LocalEngine, state: State, seat: Seat) {
  const result = engine.legal(seatView(engine, state, seat))
  if (result.type !== 'ok') throw new Error('engine: no legal moves')
  return result.legal
}

/** One move of whoever must act: mostly building, so that the board fills up. */
export function playOne(
  engine: LocalEngine,
  state: State,
  seat: Seat,
  random: () => number
): State {
  const { moves, default: fallback } = movesOf(engine, state, seat)
  const builds = moves.filter(({ type }) => /^(place_|build_|buy_|move_robber|steal)/.test(type))
  const move = builds.length > 0 ? builds[Math.floor(random() * builds.length)] : fallback
  if (!move) throw new Error('engine: nobody can act')
  const next = play(engine, state, seat, move, random)
  if (typeof next === 'string') throw new Error(`engine: ${next}`)
  return next
}

export const mustAct = (engine: LocalEngine, state: State) =>
  seatView(engine, state).public.must_act

/** Whether seat 0 is at this moment, after `prepare`. */
function isAt(engine: LocalEngine, state: State, moment: Moment): boolean {
  const view = seatView(engine, state)
  const { phase, must_act } = view.public
  if (!must_act.includes(YOU)) return false
  if (moment === 'setup') return phase.type === 'setup_settlement'
  if (moment === 'robber') return phase.type === 'move_robber'
  return phase.type === 'main'
}

/**
 * Gives seat 0 up to `most` cards of each resource from the supply. Hands are the one thing set by
 * hand: a random game seldom has the cards for everything at once.
 */
function deal(state: State, most: number): State {
  const next = structuredClone(state)
  const own = next.players[YOU].resources
  for (const resource of RESOURCE_VALUES) {
    const cards = Math.min(next.supply[resource], Math.max(0, most - own[resource]))
    own[resource] += cards
    next.supply[resource] -= cards
  }
  return next
}

function prepare(
  engine: LocalEngine,
  state: State,
  moment: Moment,
  random: () => number
): State | null {
  if (moment === 'setup' || moment === 'robber') return state
  /** One more road of seat 0, or null when none is possible. */
  const withRoad = (before: State): State | null => {
    const rich = deal(before, 1)
    const roads = movesOf(engine, rich, YOU).moves.filter(({ type }) => type === 'build_road')
    if (roads.length === 0) return null
    const built = play(engine, rich, YOU, roads[Math.floor(random() * roads.length)], random)
    return typeof built === 'string' ? null : built
  }
  if (moment === 'main') {
    // Everything can be built. A free corner may need a road or two first.
    let next: State | null = state
    for (let roads = 0; next && roads < 5; roads++) {
      const rich = deal(next, 6)
      const kinds = new Set(movesOf(engine, rich, YOU).moves.map(({ type }) => type))
      const all = ['build_road', 'build_settlement', 'build_city'] as const
      if (all.every(type => kinds.has(type))) return rich
      next = withRoad(next)
    }
    return null
  }
  let next = structuredClone(state)
  const card = next.deck.indexOf('road_building')
  if (card < 0) return null
  next.deck.splice(card, 1)
  next.players[YOU].development.road_building += 1
  // The card finds one road left, or none.
  const wanted = { free: 15, free_one: 1, free_none: 0 }[moment]
  while (seatView(engine, next).public.players[YOU].roads_left > wanted) {
    const built = withRoad(next)
    if (!built) return null
    next = built
  }
  return movesOf(engine, next, YOU).moves.some(({ type }) => type === 'play_road_building')
    ? next
    : null
}

/** A game of this seed at this moment, or null. */
export function gameAt(engine: LocalEngine, moment: Moment, seed: number): State | null {
  for (let attempt = 0; attempt < 40; attempt++) {
    const random = randomFrom(seed * 1000 + attempt)
    const config: Config = { mode: 'variable', colours: ['blue', 'red', 'orange', 'white'] }
    const start = newGame(engine, config, hex(192, random))
    if (start.type !== 'ok') return null
    let state = start.state
    for (let move = 0; move < 900; move++) {
      const [seat] = mustAct(engine, state)
      if (seat === undefined) break
      if (isAt(engine, state, moment)) {
        const ready = prepare(engine, state, moment, random)
        if (ready) return ready
      }
      state = playOne(engine, state, seat, random)
    }
  }
  return null
}
