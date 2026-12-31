/**
 * Games of Murallas y Estandartes for the specs. A game of bots seldom comes to an attack or an end
 * soon, so a real room starts and its game goes on from a position of backend/tests/e2e/murallas.py.
 * From there every move goes through the page and the server judges it.
 */
import { execFile } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'
import { authHeaders, createRoom, expect, type APIRequestContext, type TestUser } from '../fixtures'
import { putState, readState, type Cards, type State } from './game-state'

export const MURALLAS = { type: 'murallas' } as const
const BACKEND = fileURLToPath(new URL('../../../backend', import.meta.url))
const SCRIPT = fileURLToPath(new URL('murallas.py', import.meta.url))

type Quarter = 'works' | 'fair' | 'watch'
export interface WallsState extends State {
  phase: State['phase'] & { turn: { active: number; first: number } }
  expansion: {
    quarters: Record<Quarter, number[]>
    landmarks: Record<Quarter, number | null>
    walls: number[]
    ruins: number[]
    banners: { hex: number; seat: number; rank: number }[]
    raid: {
      campaign: number
      day: number
      attacks: number
      target: number | null
      ambushed: boolean
      scouted: boolean
    }
    laurels: number[]
    board: Record<Quarter, string>
    turn: { worked: number[]; proclaimed: boolean; free_marches: number }
  }
}

const run = promisify(execFile)
export async function ask<Answer>(...what: string[]): Promise<Answer> {
  const command = ['run', '--frozen', 'python', SCRIPT, ...what]
  const { stdout } = await run('uv', command, { cwd: BACKEND, maxBuffer: 1 << 24 })
  return JSON.parse(stdout) as Answer
}

/** A room for three with bots in the other seats, and its game. Seat 0 is the user. */
export async function startRoom(
  api: APIRequestContext,
  user: TestUser,
  more: { spectators?: boolean } = {}
) {
  const headers = authHeaders(user)
  const room = await createRoom(api, user, {
    expansion: MURALLAS,
    players: 3,
    turn_seconds: null,
    bots: 'easy',
  })
  const path = `/rooms/${room.room_id}`
  const ok = async (answer: ReturnType<typeof api.put>) => expect((await answer).ok()).toBe(true)
  for (const seat of [1, 2]) await ok(api.put(`${path}/seats/${seat}/bot`, { headers, data: {} }))
  if (more.spectators) await ok(api.put(`${path}/spectators`, { headers, data: { allowed: true } }))
  await ok(api.post(`${path}/start`, { headers }))
  return { game: room.room_id, code: room.code }
}

/** Lets this game go on from a position, in which it is the turn of seat 0. */
export async function goOnFrom(
  game: string,
  position: string[],
  change: (state: WallsState) => void = () => {}
) {
  const state = await ask<WallsState>(...position)
  change(state)
  putState(game, state, [0])
}

const KINDS = ['wood', 'brick', 'wool', 'wheat', 'ore', 'tile', 'ale', 'steel'] as const
type Hand = Partial<Record<(typeof KINDS)[number], number>>

/** Gives a seat these cards and no others. The rest of what there is goes to the supply. */
export function hold(state: WallsState, seat: number, cards: Hand) {
  const supply: Hand = state.supply
  const player = state.players[seat]
  const held: Hand = player.resources
  // A good without cards has no key (contracts/engine.schema.json).
  for (const [index, kind] of KINDS.entries()) {
    supply[kind] = (supply[kind] ?? 0) + (held[kind] ?? 0) - (cards[kind] ?? 0)
    if (index >= 5 && !supply[kind]) delete supply[kind]
  }
  const kept = KINDS.filter((kind, index) => index < 5 || cards[kind])
  player.resources = Object.fromEntries(kept.map(kind => [kind, cards[kind] ?? 0])) as Cards
}

export const wallsOf = (game: string) => (readState(game) as WallsState).expansion
export const handOf = (game: string) => readState(game).players[0].resources as Cards & Hand
