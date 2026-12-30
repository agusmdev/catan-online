/** Small things that only the movements use: a good for each resource, and the banner of the winner. */
import { BoxGeometry } from 'three'
import { ball, box, cone, merge, pillar, shape } from '../build'
import { THING } from '../palette'
import type { SimpleModel } from '../simple'

/** Each fits a ball of about this size around its middle. */
export const GOOD_SIZE = 0.34

const log = (x: number, y: number, turn = 0) => {
  const at = { x, y, turn: turn + Math.PI / 2, lean: Math.PI / 2 }
  return [
    shape(pillar(0.052, 0.056, 0.32, 9).translate(0, -0.16, 0), THING.trunk, at),
    shape(pillar(0.043, 0.043, 0.326, 9).translate(0, -0.163, 0), '#d9b27c', at),
  ]
}

const wood = (): SimpleModel => ({
  body: merge([
    ...log(-0.056, -0.05),
    ...log(0.056, -0.05),
    ...log(0, 0.045),
    shape(box(0.24, 0.018, 0.03), '#c9a86a', { y: -0.115, z: 0.08 }),
    shape(box(0.13, 0.016, 0.03), '#c9a86a', { y: 0.095, z: 0.08 }),
  ]),
})

const brick = (): SimpleModel => ({
  body: merge([
    shape(box(0.145, 0.08, 0.2), THING.brick, { x: -0.077, y: -0.1 }),
    shape(box(0.145, 0.08, 0.2), '#b95f3a', { x: 0.077, y: -0.1 }),
    shape(box(0.2, 0.08, 0.145), '#c06a43', { y: -0.018, z: -0.02, turn: 0.12 }),
    shape(box(0.145, 0.075, 0.2), THING.clay, { x: 0.01, y: 0.064, turn: 0.5 }),
  ]),
})

const wool = (): SimpleModel => ({
  body: merge([
    shape(ball(0.105, 2), THING.wool, { x: -0.06, y: -0.02, scale: [1, 0.95, 1.15] }),
    shape(ball(0.105, 2), '#fbf5e6', { x: 0.065, y: -0.015, z: 0.02, scale: [1, 0.95, 1.1] }),
    shape(ball(0.09, 2), '#fffaf0', { y: 0.055, z: -0.01 }),
    shape(ball(0.075, 2), '#e9dcc0', { x: 0.01, y: -0.03, z: 0.09 }),
    shape(box(0.03, 0.215, 0.27), '#9c3b30', { y: -0.105, z: 0.005 }),
  ]),
})

const wheat = (): SimpleModel => {
  const stalks = Array.from({ length: 11 }, (_, index) => {
    const turn = index * 2.4
    const far = index === 0 ? 0 : 0.045 + 0.02 * (index % 3)
    const [x, z] = [Math.cos(turn) * far, Math.sin(turn) * far]
    const colour = index % 3 ? THING.wheat : '#dfa638'
    return [
      shape(pillar(0.012, 0.012, 0.2, 5), '#cf9a35', { x: x * 0.75, y: -0.16, z: z * 0.75 }),
      shape(cone(0.034, 0.05, 6).rotateX(Math.PI), colour, { x: x * 1.3, y: 0.05, z: z * 1.3 }),
      shape(cone(0.034, 0.12, 6), colour, { x: x * 1.3, y: 0.048, z: z * 1.3 }),
    ]
  }).flat()
  return {
    body: merge([...stalks, shape(pillar(0.072, 0.072, 0.035, 10), '#8d3a2a', { y: -0.075 })]),
  }
}

const ore = (): SimpleModel => ({
  body: merge([
    shape(ball(0.12), '#6d7284', { x: -0.045, y: -0.03, turn: 0.4, scale: [1.05, 0.9, 1] }),
    shape(ball(0.095), '#868ca1', { x: 0.085, y: -0.045, z: 0.03, turn: 1.3 }),
    shape(ball(0.075), '#9aa1b8', { x: 0.01, y: 0.07, z: 0.01, turn: 2.2 }),
    // Veins of metal that the light finds.
    shape(ball(0.03), '#f2d27a', { x: -0.06, y: 0.05, z: 0.085 }),
    shape(ball(0.025), '#f2d27a', { x: 0.1, y: 0.01, z: 0.105 }),
    shape(ball(0.022), '#cfe0ff', { x: 0.02, y: 0.1, z: 0.075 }),
  ]),
})

/** The cloth hangs from a yard on its pole, towards +X, and waves: see materials.ts. */
const banner = (): SimpleModel => ({
  body: merge([
    shape(pillar(0.011, 0.015, 0.92, 7), THING.trunk),
    shape(ball(0.03, 1), THING.gold, { y: 0.94 }),
    shape(pillar(0.008, 0.008, 0.3, 6).rotateZ(-Math.PI / 2), THING.trunk, { x: 0, y: 0.88 }),
  ]),
  player: merge([shape(cloth(0.25, 0.42), '#ffffff', { x: 0.15, y: 0.66 })]),
})

/** Fine enough to wave, with two points at its lower end. */
function cloth(w: number, h: number) {
  const sheet = new BoxGeometry(w, h, 0.008, 8, 8, 1)
  const points = sheet.getAttribute('position')
  for (let i = 0; i < points.count; i++) {
    const low = Math.max(0, -points.getY(i) / h - 0.2) / 0.3
    const cut = Math.max(0, 1 - Math.abs(Math.abs(points.getX(i)) - w / 4) / (w / 4))
    points.setY(i, points.getY(i) + low * (1 - cut) * 0.09)
  }
  return sheet
}

export const GOODS = {
  good_wood: wood,
  good_brick: brick,
  good_wool: wool,
  good_wheat: wheat,
  good_ore: ore,
  banner,
}
