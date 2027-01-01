/**
 * The game as the database has it, played again by the engine (record.py), against what every browser
 * got and showed. The referee judges each move of it, those of bots and clocks too.
 */
import { execFile } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'
import type { GameEvent, Move, MoveOrigin, Seat, SeatView } from '../../../src/types/play'
import { sum } from './board'
import type { ExpansionPlay } from './expansion'
import type { Person } from './people'
import { judge } from './referee'
import { BACKEND, type Site } from './site'

const run = promisify(execFile)
const RECORD = fileURLToPath(new URL('record.py', import.meta.url))

interface Step {
  seq: number
  seat: Seat
  origin: MoveOrigin
  id: string | null
  move: Move
  /** By seat. */
  views: SeatView[]
  events: GameEvent[][]
}

export interface StoredGame {
  /** The first is the start, before any move. */
  steps: Step[]
  end: {
    status: string
    kind: string
    last: number
    winner: Seat | null
    minutes: number | null
    seats: { seat: Seat; points: number | null; place: number | null; outcome: string | null }[]
  }
}

export async function readStored(site: Site, gameId: string): Promise<StoredGame> {
  const python = `${BACKEND}/.venv/bin/python`
  const { stdout } = await run(python, [RECORD, site.dbUrl, gameId], {
    cwd: BACKEND,
    maxBuffer: 1 << 30,
  })
  const lines = stdout.trim().split('\n')
  const end = JSON.parse(lines.pop()!) as StoredGame['end']
  return { steps: lines.map(line => JSON.parse(line) as Step), end }
}

/** The same text for the same value, whatever the order of its keys. */
const text = (value: unknown): string =>
  JSON.stringify(value, (_, one: unknown) =>
    one && typeof one === 'object' && !Array.isArray(one)
      ? Object.fromEntries(Object.entries(one).sort(([a], [b]) => (a < b ? -1 : 1)))
      : one
  )

/** Everything in which the browsers and the stored game differ, and every rule that a move broke. */
export function compareStored(
  { steps, end }: StoredGame,
  people: Person[],
  play: ExpansionPlay | null
): string[] {
  const faults: string[] = []
  const stored = new Map(steps.flatMap(step => (step.id ? [[step.id, step] as const] : [])))
  const sentBy = new Map<string, Seat>()
  for (const { name, seat, watchers } of people) {
    for (const watcher of watchers) {
      for (const [seq, { view, events }] of watcher.moments) {
        const step = steps[seq]
        if (!step) faults.push(`${name} saw move ${seq}, which is not stored`)
        else if (text(view) !== text(step.views[seat]))
          faults.push(`${name} saw another table after move ${seq}`)
        else if (text(events) !== text(step.events[seat]))
          faults.push(`${name} was told something else about move ${seq}`)
      }
      for (const { id, move, rejected, isOrphan } of watcher.sent) {
        sentBy.set(id, seat)
        const step = stored.get(id)
        if (!step && !rejected && !isOrphan) faults.push(`${name}: ${move.type} is lost`)
        if (step && rejected) faults.push(`${name}: ${move.type} was refused and counts`)
        if (step && text(step.move) !== text(move))
          faults.push(`${name}: ${move.type} is stored as ${text(step.move)}`)
      }
    }
    // Whoever had one page and a good line lost no move and missed none.
    const seen = new Set(watchers.flatMap(({ moments }) => [...moments.keys()]))
    if (!seen.has(end.last)) faults.push(`${name} never saw the last move`)
  }
  for (const { seq, seat, origin, id } of steps.slice(1))
    if (origin === 'player' && sentBy.get(id!) !== seat)
      faults.push(`move ${seq} of seat ${seat} was sent by none of their pages`)

  const { phase } = steps.at(-1)!.views[0].public
  if (phase.type === 'finished') {
    if (end.winner !== phase.winner)
      faults.push(`the winner is stored as ${end.winner}, not ${phase.winner}`)
    for (const { seat, points } of phase.results)
      if (end.seats[seat].points !== points)
        faults.push(`seat ${seat} has ${end.seats[seat].points} stored, not ${points}`)
  }
  steps.forEach(({ seq, seat, views, events }, index) => {
    if (index === 0) return
    const moment = (step: Step) =>
      step.views.map((view, viewer) => ({ view, events: step.events[viewer] }))
    const now = views.map((view, viewer) => ({ view, events: events[viewer] }))
    for (const fault of judge(moment(steps[index - 1]), now, play?.rules))
      faults.push(`move ${seq} of seat ${seat}: ${fault}`)
  })
  return faults
}

/** What was done at the table, by whom it was sent. */
export function countMoves({ steps }: StoredGame, play: ExpansionPlay | null) {
  const byHand: Record<string, number> = {}
  const byOthers: Record<string, number> = {}
  const happened: Record<string, number> = {}
  const add = (counts: Record<string, number>, name: string) =>
    (counts[name] = (counts[name] ?? 0) + 1)
  steps.forEach(({ origin, move, seat, events }, index) => {
    if (index === 0) return
    const before = steps[index - 1].views[seat].public.phase
    add(origin === 'player' ? byHand : byOthers, play?.kindOf(move) ?? kindOf(move, before))
    if (origin !== 'player') add(happened, `moves of a ${origin}`)
    for (const event of events[seat]) {
      if (event.type === 'award_changed')
        add(happened, `${event.award} ${event.previous === null ? 'won first' : 'changes hands'}`)
      if (event.type === 'dice_rolled' && event.dice[0] + event.dice[1] === 7) add(happened, 'a 7')
      if (event.type === 'theft_seen' || event.type === 'theft_empty') add(happened, 'a theft')
      if (event.type === 'resources_produced' && event.shortages.length > 0)
        add(happened, 'a shortage')
    }
  })
  return { byHand, byOthers, happened }
}

function kindOf(move: Move, phase: SeatView['public']['phase']): string {
  const trade = phase.type === 'main' ? phase.trade : null
  switch (move.type) {
    case 'trade_supply':
      return `trade_supply ${move.rate}:1`
    case 'offer_trade':
      return sum(move.give) > 0 && sum(move.get) > 0 ? 'offer_trade' : 'offer_trade, open request'
    case 'propose_trade':
      if (trade?.offer?.type === 'offer') return 'propose_trade, counteroffer'
      return trade?.offer ? 'propose_trade, to a request' : 'propose_trade, own idea'
    case 'confirm_trade':
      return trade?.proposals.some(({ seat }) => seat === move.seat)
        ? 'confirm_trade, a proposal'
        : 'confirm_trade, own offer'
    case 'place_road':
      return phase.type === 'road_building' ? 'place_road, by the card' : 'place_road, setup'
    default:
      return move.type
  }
}
