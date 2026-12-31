import type { MareasView, PublicView, Seat } from '@/lib/engine/contract'

/** What Mareas shows of a game, or null in any other game. */
export const mareasOf = ({ expansion }: PublicView): MareasView | null =>
  expansion?.type === 'mareas' ? expansion : null

export const flagsOf = ({ flags }: MareasView, seat: Seat) =>
  flags.filter(flag => flag.seat === seat).length

/**
 * Each flag with its key, and how many stand at the same building before it: two do where fog joined
 * two islands (R-MAR-33).
 */
export const standingFlags = ({ flags }: MareasView) =>
  flags.map((flag, i) => {
    const before = flags.slice(0, i).filter(({ corner }) => corner === flag.corner).length
    const key = before > 0 ? `flag-${flag.corner}-${before}` : `flag-${flag.corner}`
    return { ...flag, before, key }
  })
export type StandingFlag = ReturnType<typeof standingFlags>[number]

export const shipsOf = ({ ships }: MareasView, seat: Seat) =>
  ships.flatMap((owner, edge) => (owner === seat ? [edge] : []))
