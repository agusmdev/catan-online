import type { PublicView, Seat } from '@/lib/engine/contract'

/** The points of a seat that everybody may see: with the victory cards at the end (R-WIN-6). */
export const pointsOf = ({ phase, players }: PublicView, seat: Seat) =>
  (phase.type === 'finished' && phase.results.find(result => result.seat === seat)?.points) ||
  players[seat].public_points
