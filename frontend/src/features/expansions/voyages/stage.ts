/** The sea and the rim of the two boards of Voyages: assets/src3d/voyages/README.md, "The two boards". */
import type { Board } from '@/lib/engine/contract'
import type { Stage3D } from '../parts'

/** From the middle of the board to the near and the far side of the rim. Its angles are those of a regular hexagon. */
const SIDE = 6.16

/** The corners of the rim, from that of the right end, which is so far from the middle. */
function rim(end: number): Stage3D['corners'] {
  const x = end - SIDE / Math.sqrt(3)
  return [
    { x: end, z: 0 },
    { x, z: SIDE },
    { x: -x, z: SIDE },
    { x: -end, z: 0 },
    { x: -x, z: -SIDE },
    { x, z: -SIDE },
  ]
}

const SMALL: Stage3D = {
  sea: 'sea_voyages_small',
  rim: 'frame_voyages_small',
  corners: rim(8.85),
  light: 1.63,
  aside: {
    candle: { x: 2.1, z: -0.5 },
    flame: { x: 2.1, z: -0.5 },
    coins: { x: 1.3, z: 0.4 },
    map: { x: -1.6, z: -0.3 },
    nuts: { x: -3.9, z: 0 },
    tankard: { x: 0.9, z: 0 },
    dicecup: { x: 1.8, z: 0 },
  },
}
const LARGE: Stage3D = {
  sea: 'sea_voyages_large',
  rim: 'frame_voyages_large',
  corners: rim(10.58),
  light: 1.93,
  aside: {
    candle: { x: 3.9, z: -0.7 },
    flame: { x: 3.9, z: -0.7 },
    coins: { x: 2.9, z: 0.8 },
    map: { x: -3.3, z: -0.5 },
    nuts: { x: -5.7, z: 0 },
    tankard: { x: 2.6, z: 0 },
    dicecup: { x: 3.6, z: 0 },
  },
}

/** 51 hexes for up to 4 players, and 65 for 5 and 6. */
export const stageOf = ({ hexes }: Pick<Board, 'hexes'>) => (hexes.length > 51 ? LARGE : SMALL)
