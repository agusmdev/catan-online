import type { MareasView, PublicView, Seat } from '@/lib/engine/contract'

/** What Mareas shows of a game, or null in any other game. */
export const mareasOf = ({ expansion }: PublicView): MareasView | null =>
  expansion?.type === 'mareas' ? expansion : null

export const flagsOf = ({ flags }: MareasView, seat: Seat) =>
  flags.filter(flag => flag.seat === seat).length

export const shipsOf = ({ ships }: MareasView, seat: Seat) =>
  ships.flatMap((owner, edge) => (owner === seat ? [edge] : []))
