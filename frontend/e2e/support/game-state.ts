/**
 * Reads and changes the stored state of a game. Only for what no request can ask for: the cards of
 * a hand, which the dice decide. Moves still go through the app, and the server judges them.
 */
import { execFileSync, spawn } from 'node:child_process'
import { once } from 'node:events'
import { DB_CONTAINER } from './stack'

export const RESOURCES = ['wood', 'brick', 'wool', 'wheat', 'ore'] as const
export type Resource = (typeof RESOURCES)[number]
export type Cards = Record<Resource, number>
type Development = 'knight' | 'victory_point' | 'road_building' | 'year_of_plenty' | 'monopoly'

/** The parts of the state that specs use. */
export interface State {
  phase: { type: string; turn?: { active: number }; dice?: number[]; trade?: object }
  board: { hexes: { number?: number }[] }
  robber: number
  buildings: ({ seat: number; piece: 'settlement' | 'city' } | null)[]
  supply: Cards
  deck: string[]
  largest_army: number | null
  players: {
    resources: Cards
    development: Record<Development, number>
    played: { knight: number }
  }[]
}

/** Runs a query on the database of this run, for state that no endpoint can make. */
export function sql(query: string, database = 'app'): string {
  const psql = ['psql', '-U', 'app', '-d', database, '-tA', '-v', 'ON_ERROR_STOP=1']
  return execFileSync('docker', ['exec', '-i', DB_CONTAINER, ...psql], {
    input: query,
    encoding: 'utf8',
  })
}

/** Keeps the row of a room or its game busy for some seconds, as a server does that is slow. */
export async function holdGame(id: string, seconds: number) {
  const psql = ['psql', '-U', 'app', '-d', 'app', '-tA', '-v', 'ON_ERROR_STOP=1']
  const child = spawn('docker', ['exec', '-i', DB_CONTAINER, ...psql])
  child.stdin.end(
    `BEGIN; SELECT 'held' FROM games WHERE id = '${id}' FOR UPDATE; SELECT pg_sleep(${seconds}); COMMIT;`
  )
  // The answer to the first SELECT: from now on everybody else waits.
  await once(child.stdout, 'data')
}

export const readState = (game: string) =>
  JSON.parse(sql(`SELECT state FROM games WHERE id = '${game}'`)) as State

/** Changes what the seats hold. Every card comes from the supply or the deck, or goes back. */
export function deal(game: string, change: (state: State) => void) {
  const state = readState(game)
  change(state)
  putState(game, state)
}

/** `awaited`: the seats that the server waits for, when they are others than before. */
export function putState(game: string, state: State, awaited?: number[]) {
  const json = JSON.stringify(state).replaceAll("'", "''")
  const seats = awaited ? `, awaited_seats = '{${awaited.join()}}'` : ''
  sql(`UPDATE games SET state = '${json}'${seats} WHERE id = '${game}'`)
}

export function giveCards(state: State, seat: number, amount: number) {
  const hand = state.players[seat].resources
  for (const resource of RESOURCES) {
    state.supply[resource] += hand[resource] - amount
    hand[resource] = amount
  }
}

/** Takes cards of one kind out of the deck. */
export function draw(state: State, card: Development, count: number) {
  for (let left = count; left > 0; left--) {
    const place = state.deck.indexOf(card)
    if (place < 0) throw new Error(`no ${card} left in the deck`)
    state.deck.splice(place, 1)
  }
}
