/** Where ships and raiders lie on a sea hex of the 3D board: x and z from its centre, in its sides. */
import type { Spot } from '@/features/board3d/world'

const row = (z: number, ...all: number[]): Spot[] => all.map(x => ({ x, z }))
const FOUR = [...row(-0.3, -0.28, 0.28), ...row(0.3, -0.28, 0.28)]
const SIX = [...row(-0.3, -0.47, 0, 0.47), ...row(0.3, -0.47, 0, 0.47)]
/** So many ships as fill it, that nobody moves up when one more comes or goes. */
const SHIPS = [row(0, 0), row(0, 0), row(0, -0.28, 0.28), FOUR, FOUR, SIX, SIX]

/** A raider is long and high, so it lies behind the ships, and they come closer together. */
const RAIDER = { alone: { x: 0, z: 0 }, behind: { x: 0, z: -0.5 } }
const THREE = row(0.2, -0.47, 0, 0.47)
const TWO_ROWS = [...row(-0.03, -0.47, 0, 0.47), ...row(0.45, -0.47, 0, 0.47)]
const UNDER_RAIDER = [[], row(0.2, 0), row(0.2, -0.28, 0.28), THREE, TWO_ROWS, TWO_ROWS, TWO_ROWS]

/** One place for each of so many ships, in the order of their seats, and that of the raider. */
export const placesAfloat = (ships: number, withRaider: boolean) => ({
  ships: (withRaider ? UNDER_RAIDER : SHIPS)[ships].slice(0, ships),
  raider: ships > 0 ? RAIDER.behind : RAIDER.alone,
})

const away = (a: Spot, b: Spot) => Math.hypot(a.x - b.x, a.z - b.z)

/** Where one more has the most room between these. */
export function freeSpot(taken: readonly Spot[]): Spot {
  const room = (spot: Spot) => Math.min(...taken.map(other => away(spot, other)))
  return [{ x: 0, z: 0 }, ...FOUR, ...SIX].reduce((best, spot) =>
    room(spot) > room(best) ? spot : best
  )
}
