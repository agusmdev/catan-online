/** What the robber's panels work out from the view and the log. */
import { layoutOf } from '@/features/board/geometry'
import { partsOf } from '@/features/expansions/registry'
import type { GameEvent, Hex, ResourceCounts, Seat, View } from '@/lib/engine/contract'
import type { LoggedMove } from '@/lib/socket/machine'

/**
 * Whom `active` may steal from on a hex, in the order of their seats. A building may be of a seat that
 * is no player, and an expansion may spare somebody.
 */
export function neighboursOf({ public: view }: View, hex: Hex, active: Seat): Seat[] {
  const { board, buildings, players, expansion } = view
  const isSafe = (seat: Seat) => !!expansion && !!partsOf(expansion).isSafeFromRobber?.(view, seat)
  const seats = layoutOf(board).map.hexes[hex].corners.flatMap(
    corner => buildings[corner]?.seat ?? []
  )
  return [...new Set(seats)]
    .filter(seat => seat !== active && seat < players.length && !isSafe(seat))
    .sort((a, b) => a - b)
}

/** Who already discarded for the seven on the table. */
export function discardedSince(log: LoggedMove[]): Seat[] {
  let seats: Seat[] = []
  for (const event of log.flatMap(({ events }) => events)) {
    if (event.type === 'dice_rolled') seats = []
    if (event.type === 'cards_discarded') seats.push(event.seat)
  }
  return seats
}

export type Theft = Extract<GameEvent, { type: 'theft_seen' | 'theft_hidden' | 'theft_empty' }>

/** The last theft, with the number of its move. */
export function lastTheft(log: LoggedMove[]): { seq: number; theft: Theft } | null {
  let last: { seq: number; theft: Theft } | null = null
  for (const { seq, events } of log) {
    for (const event of events) {
      if (
        event.type === 'theft_seen' ||
        event.type === 'theft_hidden' ||
        event.type === 'theft_empty'
      )
        last = { seq, theft: event }
    }
  }
  return last
}

/** The last thing the timer discarded for this seat. */
export function lastTimedDiscard(
  log: LoggedMove[],
  me: Seat | null
): { seq: number; cards: ResourceCounts } | null {
  let last: { seq: number; cards: ResourceCounts } | null = null
  for (const { seq, origin, events } of log) {
    for (const event of events) {
      if (origin === 'timer' && event.type === 'cards_discarded' && event.seat === me)
        last = { seq, cards: event.cards }
    }
  }
  return last
}
