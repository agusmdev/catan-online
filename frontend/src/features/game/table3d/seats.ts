import type { PublicPlayer, Seat } from '@/lib/engine/contract'

/** A side of the table, seen from the reader's chair. */
export type Side = 'near' | 'left' | 'farleft' | 'across' | 'farright' | 'right'

const SIDES: Record<number, Side[]> = {
  2: ['near', 'across'],
  3: ['near', 'left', 'right'],
  4: ['near', 'left', 'across', 'right'],
  5: ['near', 'left', 'farleft', 'farright', 'right'],
  6: ['near', 'left', 'farleft', 'across', 'farright', 'right'],
}

/**
 * Where everybody sits: the next seat is on the left, and so on clockwise (O-SEAT-1), as round a
 * real table. A spectator stands behind the first seat.
 */
export function sidesOf(players: PublicPlayer[], me: Seat | null): { seat: Seat; side: Side }[] {
  const from = me ?? 0
  return SIDES[players.length].map((side, step) => ({
    seat: (from + step) % players.length,
    side,
  }))
}
