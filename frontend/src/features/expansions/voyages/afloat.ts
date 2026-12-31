/** Where ships and raiders lie on a sea hex of the 3D board: x and z from its centre, in its sides. */
import type { Spot } from '@/features/board3d/world'

const row = (z: number, ...all: number[]): Spot[] => all.map(x => ({ x, z }))
const FOUR = [...row(-0.3, -0.28, 0.28), ...row(0.3, -0.28, 0.28)]
const SIX = [...row(-0.3, -0.47, 0, 0.47), ...row(0.3, -0.47, 0, 0.47)]
/** So many ships as fill it, that nobody moves up when one more comes or goes. */
const SHIPS = [row(0, 0), row(0, 0), row(0, -0.28, 0.28), FOUR, FOUR, SIX, SIX]

/** A raider is long and high, so it lies behind the ships. */
const RAIDER = { alone: { x: 0, z: 0 }, behind: { x: 0, z: -0.5 }, farBehind: { x: 0, z: -0.6 } }
const NEAR = [[], row(0.2, 0), row(0.2, -0.28, 0.28), row(0.2, -0.47, 0, 0.47)]
/** Two rows and a raider have room only when the ships are smaller. */
const CROWD = { spots: [...row(0, -0.42, 0, 0.42), ...row(0.45, -0.42, 0, 0.42)], scale: 0.8 }

/** Where so many ships lie, in the order of their seats, how large they are, and where the raider lies. */
export function placesAfloat(ships: number, withRaider: boolean) {
  const isCrowd = withRaider && ships > 3
  const spots = isCrowd ? CROWD.spots : (withRaider ? NEAR : SHIPS)[ships]
  return {
    ships: spots.slice(0, ships),
    scale: isCrowd ? CROWD.scale : 1,
    raider: ships === 0 ? RAIDER.alone : isCrowd ? RAIDER.farBehind : RAIDER.behind,
  }
}

const away = (a: Spot, b: Spot) => Math.hypot(a.x - b.x, a.z - b.z)

/** Two ships this far apart do not touch. */
const APART = 0.42
const JOINS = {
  ship: [...row(0, -0.5, 0.5), ...FOUR, ...SIX, ...CROWD.spots],
  raider: [RAIDER.behind, RAIDER.farBehind],
}

/** Where one more is shown beside these before it is there: the first place with room, or the widest. */
export function freeSpot(taken: readonly Spot[], piece: keyof typeof JOINS): Spot {
  if (taken.length === 0) return RAIDER.alone
  const room = (spot: Spot) => Math.min(...taken.map(other => away(spot, other)))
  const spots = JOINS[piece]
  return (
    spots.find(spot => room(spot) >= APART) ??
    spots.reduce((best, spot) => (room(spot) > room(best) ? spot : best))
  )
}
