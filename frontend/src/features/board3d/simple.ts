/**
 * Our own simple shapes: for the small things that no file brings, and for what stands around the
 * island until the file of the sea is here, or when it does not come.
 */
import type { BufferGeometry } from 'three'
import { box, merge, shape } from './build'
import { GOODS } from './motion/goods'
import { THING } from './palette'

export interface SimpleModel {
  /** Everything with its own colours. */
  body?: BufferGeometry
  /** White: the code paints it in the colour and the pattern of a player. */
  player?: BufferGeometry
}

/** The sail of a harbour, which says what it takes. */
const sail = (): SimpleModel => ({
  body: merge([
    shape(box(0.58, 0.34, 0.05), THING.sail, { y: -0.17, z: 0.035 }),
    shape(box(0.64, 0.035, 0.05), THING.trunk, { y: 0.17, z: 0.035 }),
  ]),
})

// ---- Around the island ----

const pier = (): SimpleModel => ({
  body: merge([
    shape(box(0.36, 0.025, 0.1), THING.plank),
    ...[-0.14, 0.02, 0.15].map(x => shape(box(0.022, 0.08, 0.13), THING.trunk, { x, y: -0.045 })),
  ]),
})

/** One of six beams around the sea. It is drawn at the centre of the island. */
function frame(side: number): SimpleModel {
  const APART = 5.32
  const length = (APART * 2) / Math.sqrt(3) + 0.18
  const turn = (side * Math.PI) / 3
  return {
    body: merge([
      shape(box(length, 0.26, 0.34), THING.oak, {
        x: Math.sin(turn) * APART,
        y: -0.24,
        z: Math.cos(turn) * APART,
        turn,
      }),
      shape(box(length * 0.96, 0.02, 0.08), THING.gold, {
        x: Math.sin(turn) * APART,
        y: 0.02,
        z: Math.cos(turn) * APART,
        turn,
      }),
    ]),
  }
}

export const SEA_LEVEL = -0.09

/** By node name. Each one is made when it is first needed. */
export const SIMPLE: Record<string, () => SimpleModel> = {
  ...GOODS,
  pier,
  port_sign: sail,
  ...Object.fromEntries(
    Array.from({ length: 6 }, (_, side) => [`frame_${side + 1}`, () => frame(side)])
  ),
}
