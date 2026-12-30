/**
 * The movements of the scene. Each is made once, when it starts, and then says how everything is at
 * any moment of it, in ms. Heavy things fall, touch and rest; nothing floats longer than it is read.
 */
import type { Colour, Corner, Hex, Seat } from '@/lib/engine/contract'
import type { Spot } from '../world'
import type { Brush, Throw } from './Brush'
import {
  clamp,
  drop,
  during,
  easeIn,
  easeInOut,
  easeOut,
  hill,
  mix,
  overshoot,
  scatter,
} from './ease'
import { GOOD_SIZE } from './goods'
import { inRow, TIME, walkTime, type Act, type Built, type Good } from './story'
import { victory } from './victory'

export interface Movement {
  length: number
  draw: (ms: number) => void
}

export function movementOf(act: Act, brush: Brush, seed: number): Movement {
  switch (act.kind) {
    case 'roll':
      return roll(brush, act, seed)
    case 'harvest':
      return later(act.at, harvest(brush, act.goods))
    case 'build':
      return later(act.at, build(brush, act.seat, act.own, act.built), true)
    case 'robber':
      return robber(brush, act.from, act.to, act.own)
    case 'route':
      return later(act.at, route(brush, act.seat))
    case 'mark':
      return later(act.at, light(brush, act.place))
    case 'victory':
      return victory(brush, act.winner)
  }
}

/** `isReady`: it is also asked before its time, because it hides what is not there yet. */
const later = (at: number, { length, draw }: Movement, isReady = false): Movement => ({
  length: at + length,
  draw: ms => {
    if (ms >= at || isReady) draw(ms - at)
  },
})

const DUST = { day: '#cbb38d', night: '#7d6a58' }
const dustOf = (brush: Brush) => (brush.isNight ? DUST.night : DUST.day)

/** A ring of dust that a heavy thing pushes away when it lands. */
function dust(brush: Brush, at: Spot, ms: number, power = 1, seed = 1) {
  const length = 620
  if (!brush.isFull || ms < 0 || ms > length) return
  const t = ms / length
  const count = Math.round(11 * power)
  for (let i = 0; i < count; i++) {
    const turn = ((i + scatter(seed + i)) / count) * Math.PI * 2
    const far = (0.13 + 0.24 * easeOut(t) * (0.6 + scatter(seed + i * 3))) * power
    brush.puff(
      at.x + Math.cos(turn) * far,
      0.03 + 0.09 * easeOut(t) * scatter(seed + i * 7),
      at.z + Math.sin(turn) * far,
      (0.12 + 0.2 * easeOut(t)) * power,
      dustOf(brush),
      0.34 * (1 - t) ** 1.6
    )
  }
}

// ---- Dice ----

function roll(brush: Brush, { seat, dice, stays }: Omit<Throw, 'seed'>, seed: number): Movement {
  let home: Spot | null = null
  return {
    length: TIME.diceGone,
    draw(ms) {
      const thrown = brush.roll({ dice, seat, seed, stays }, ms)
      if (!thrown) return
      const { root } = thrown.roll
      if (thrown.at.isHome) {
        root.visible = ms < TIME.diceRest + TIME.diceSwap
        return
      }
      const rest = thrown.at
      const leave = easeIn(during(ms, TIME.diceLeave, TIME.diceGone - TIME.diceLeave))
      if (leave === 0) return
      // The hand of the next player takes them.
      home ??= brush.anchor({ seat })
      root.position.set(
        mix(rest.x, home.x, leave * 0.55),
        rest.y + hill(leave * 0.7) * 0.8,
        mix(rest.z, home.z, leave * 0.55)
      )
      root.scale.setScalar(rest.side * (1 - leave * 0.92))
    },
  }
}

// ---- What the land gives ----

function harvest(brush: Brush, goods: Good[]): Movement {
  const hexes = [...new Set(goods.map(({ hex }) => hex))]
  const starts = goods.map((_, index) => inRow(index, goods.length, TIME.row, TIME.longestRow))
  const flights = goods.map(({ hex, card, seat }, index) => {
    const siblings = goods.filter(good => good.hex === hex)
    const place = siblings.indexOf(goods[index])
    const centre = brush.world.hexSpots[hex]
    const scale = brush.readable(centre, GOOD_SIZE, 34, 2.7)
    // Side by side at the far edge of their land, so that its number stays in view.
    const row = Math.floor(place / 3)
    const inThis = Math.min(3, siblings.length - row * 3)
    const from = {
      x: centre.x + ((place % 3) - (inThis - 1) / 2) * 0.42 * scale,
      z: centre.z - 0.62 - row * 0.3 * scale,
    }
    const to = brush.anchor({ seat, card })
    const far = Math.hypot(to.x - from.x, to.z - from.z)
    return { from, to, scale, arc: 1.15 + far * 0.15, spin: scatter(index + 3) * 0.8 - 0.4 }
  })
  const { rise, hang, fly } = TIME
  const ANSWER = 1250

  return {
    length: Math.max(ANSWER, Math.max(...starts) + rise + hang + fly),
    draw(ms) {
      for (const hex of hexes) answerOf(brush, hex, ms, ANSWER)
      goods.forEach(({ card }, index) => {
        const { from, to, scale, arc, spin } = flights[index]
        const own = ms - starts[index]
        const up = during(own, 0, rise)
        const away = during(own, rise + hang, fly)
        if (own < 0 || away >= 1) return
        const way = easeInOut(away)
        const x = mix(from.x, to.x, way)
        const z = mix(from.z, to.z, way)
        const y = mix(mix(0.02, 0.66, overshoot(up)), 0.3, way) + hill(way) * arc
        const size = scale * mix(0.25, 1, easeOut(up)) * mix(1, 0.72, easeIn(away))
        brush.put(`good_${card}`, {
          x,
          y,
          z,
          scale: size,
          turn: spin + (1 - easeOut(up)) * -1.5 + way * 2.2,
          lean: hill(way) * -0.35,
          roll: hill(way) * (to.x > from.x ? -0.3 : 0.3),
        })
        // Its shadow on the land says how high it is.
        brush.patch(x, 0.1, z, (0.2 + y * 0.07) * size, '#140b05', 0.62 / (1 + y * 0.6))
      })
    },
  }
}

/** The land that gives: it moves in its own way, and the light falls on it. */
function answerOf(brush: Brush, hex: Hex, ms: number, length: number) {
  const content = brush.view.board.hexes[hex]
  if (content.type === 'desert' || ms > length) return
  const { x, z } = brush.world.hexSpots[hex]
  const amount = Math.min(easeOut(during(ms, 0, 160)), 1 - easeInOut(during(ms, 520, length - 520)))
  brush.answer(hex, amount)
  brush.patch(x, 0.02, z, 1.02, '#ff9a2e', (brush.isNight ? 0.16 : 0.1) * amount, true)
  if (!brush.isFull) return

  if (content.terrain === 'hills') {
    const [chimney] = brush.peaksOf(hex)
    if (!chimney) return
    for (let i = 0; i < 10; i++) {
      const life = during(ms, i * 62, 640)
      if (life <= 0 || life >= 1) continue
      brush.puff(
        chimney.x + (scatter(i) - 0.35) * 0.2 * life + life * life * 0.16,
        chimney.y + easeOut(life) * 0.62,
        chimney.z + (scatter(i + 9) - 0.5) * 0.12 * life,
        0.09 + 0.3 * life,
        brush.isNight ? '#5d5552' : '#8d8580',
        0.5 * (1 - life) * clamp(life * 8)
      )
    }
    brush.puff(chimney.x, chimney.y, chimney.z, 0.2, '#ff6a1a', 0.4 * amount, true)
  }
  if (content.terrain === 'mountains') {
    brush.peaksOf(hex).forEach((peak, i) => {
      const flash = hill(during(ms, 60 + i * 130, 300))
      if (flash <= 0) return
      const y = peak.y * 0.8
      brush.puff(peak.x, y, peak.z + 0.08, 0.2 * flash, '#ffd27a', 0.32 * flash, true)
      brush.puff(peak.x, y, peak.z + 0.08, 0.06 * flash, '#fff6dc', 0.9 * flash, true)
    })
  }
}

// ---- Pieces ----

/** A warm light on the place where something new stands, for as long as it takes to find it. */
function mark(brush: Brush, at: Spot, ms: number, radius: number) {
  const shown = easeOut(during(ms, 0, 120)) * (1 - easeInOut(during(ms, 260, 640)))
  brush.patch(at.x, 0.05, at.z, radius, '#ffb04a', (brush.isNight ? 0.4 : 0.5) * shown, true)
}

/** All that is left of a movement when nothing may move. */
function light(brush: Brush, place: Extract<Act, { kind: 'mark' }>['place']): Movement {
  const { x, z } =
    'robber' in place ? brush.world.robberSpot(place.robber) : spotOf(brush, place.built)
  return {
    length: 1400,
    draw(ms) {
      const shown = easeOut(during(ms, 0, 160)) * (1 - easeInOut(during(ms, 900, 500)))
      brush.patch(x, 0.05, z, 0.7, '#ffb04a', (brush.isNight ? 0.4 : 0.5) * shown, true)
    },
  }
}

const spotOf = ({ world }: Brush, built: Built): Spot =>
  built.piece === 'road' ? world.edgeSpots[built.edge] : world.cornerSpots[built.corner]

const keyOf = (built: Built) =>
  built.piece === 'road' ? `edge-${built.edge}` : `corner-${built.corner}`

function build(brush: Brush, seat: Seat, own: boolean, built: Built): Movement {
  const spot = spotOf(brush, built)
  const key = keyOf(built)
  const lean = (ms: number, length: number) => leanTo(brush, spot, ms, length)
  if (own) return settle(brush, key, spot, built.piece === 'city' ? 1.25 : 1)
  const { colour } = brush.view.players[seat]
  if (built.piece === 'road') return planks(brush, built.edge, key, colour, lean)
  if (built.piece === 'city') return grow(brush, built.corner, key, colour, lean)

  // From the side of its owner, over the table, down on its corner.
  const hand = brush.anchor({ seat })
  const far = Math.max(0.1, Math.hypot(hand.x - spot.x, hand.z - spot.z))
  const side = { x: (hand.x - spot.x) / far, z: (hand.z - spot.z) / far }
  const reach = Math.min(1.9, far)
  const LAND = 520
  const length = 860
  // It comes from close to the eye, so it is large until it is set down.
  const large = brush.readable(spot, 0.34, 34, 2.2) + 0.5
  return {
    length: LAND + 920,
    draw(ms) {
      lean(ms, length)
      const t = during(ms, 0, length)
      const near = 1 - easeOut(during(ms, 0, LAND * 0.92))
      const height = drop(t, LAND / length, 0.035)
      const pressed = hill(during(ms, LAND - 10, 170))
      const y = ms < LAND ? height * 1.7 : height
      brush.lift(key, {
        x: side.x * reach * near,
        y,
        z: side.z * reach * near,
        lean: side.z * near * 0.4,
        roll: -side.x * near * 0.4,
        tall: 1 - pressed * 0.13,
        scale: ms < LAND ? mix(1, large, easeOut(height)) : 1,
        isHidden: ms < 0,
      })
      if (ms < 0) return
      brush.patch(
        spot.x + side.x * reach * near,
        0.02,
        spot.z + side.z * reach * near,
        0.2 + y * 0.16,
        '#1a0f08',
        clamp(1 - during(ms, LAND, 120)) * (0.55 / (1 + y * 1.4))
      )
      mark(brush, spot, ms - LAND, 0.62)
      dust(brush, spot, ms - LAND, 1.2, seat + 2)
    },
  }
}

/** It stands there already, a little loose: a push, and it is part of the island. */
function settle(brush: Brush, key: string, spot: Spot, power: number): Movement {
  const LAND = 130
  return {
    length: 760,
    draw(ms) {
      const height = drop(during(ms, 0, 260), LAND / 260, 0.02)
      brush.lift(key, {
        y: (ms < LAND ? height * 0.09 : height) * power,
        tall: 1 - hill(during(ms, LAND - 10, 170)) * 0.1,
      })
      dust(brush, spot, ms - LAND, 0.85 * power, 5)
    },
  }
}

const PLANKS = 5
/** Half of a road with its outline. */
const ROAD_HALF = 0.42

/** Plank by plank from the near end of what its owner has, each with its own small knock. */
function planks(
  brush: Brush,
  edge: number,
  key: string,
  colour: Colour,
  lean: (ms: number, length: number) => void
): Movement {
  const { map, edgeSpots } = brush.world
  const { x, z, turn, ends } = edgeSpots[edge]
  const owner = brush.view.roads[edge]
  const [a] = map.edges[edge].corners
  // From the end where their way comes from.
  const isFromStart =
    brush.view.buildings[a]?.seat === owner ||
    map.corners[a].edges.some(other => other !== edge && brush.view.roads[other] === owner)
  const GAP = 95
  const FALL = 240
  const laid = (PLANKS - 1) * GAP + FALL
  if (!brush.isFull) {
    return {
      length: 420,
      draw: ms =>
        brush.lift(key, { y: drop(during(ms, 0, 340), 0.8, 0.03) * 0.7, isHidden: ms < 0 }),
    }
  }
  return {
    length: laid + 920,
    draw(ms) {
      lean(ms, laid)
      mark(brush, edgeSpots[edge], ms - laid * 0.5, 0.75)
      if (ms < laid) brush.lift(key, { isHidden: true })
      for (let i = 0; i < PLANKS; i++) {
        const order = isFromStart ? i : PLANKS - 1 - i
        const own = ms - order * GAP
        if (own < 0) continue
        const t = during(own, 0, FALL)
        const height = drop(t, 0.8, 0.05)
        const part = (i + 0.5) / PLANKS
        const at = {
          x: x + (ends[1].x - ends[0].x) * (part - 0.5) * ROAD_HALF * 2,
          z: z + (ends[1].z - ends[0].z) * (part - 0.5) * ROAD_HALF * 2,
        }
        if (ms < laid) {
          const y = t < 0.8 ? height * 0.95 : height
          const from = -ROAD_HALF + (i / PLANKS) * ROAD_HALF * 2
          brush.put('road', {
            x,
            y,
            z,
            turn,
            roll: (1 - easeOut(t)) * (scatter(edge + i) - 0.5) * 0.5,
            colour,
            cut: [from, from + (ROAD_HALF * 2) / PLANKS],
          })
          brush.patch(at.x, 0.02, at.z, 0.1 + y * 0.1, '#1a0f08', 0.5 * easeOut(t))
        }
        dust(brush, at, own - FALL * 0.8, 0.42, i + edge)
      }
    },
  }
}

/** The houses give way, and the walls rise out of the ground where they stood. */
function grow(
  brush: Brush,
  corner: Corner,
  key: string,
  colour: Colour,
  lean: (ms: number, length: number) => void
): Movement {
  const spot = brush.world.cornerSpots[corner]
  const START = 170
  const RISE = 640
  const TOP = START + RISE
  return {
    length: 1450,
    draw(ms) {
      lean(ms, TOP)
      const down = easeIn(during(ms, 0, START + 160))
      const up = during(ms, START, RISE)
      const height = overshoot(easeInOut(up))
      const works = up > 0 && up < 1
      const shake = works ? Math.sin(ms * 0.11) * 0.012 * (1 - up) : 0
      brush.lift(key, {
        x: shake,
        y: (height - 1) * 0.58,
        tall: 1 - hill(during(ms, TOP - 40, 220)) * 0.07,
        isHidden: up <= 0,
      })
      if (down < 1) {
        brush.put('settlement', {
          x: spot.x - shake,
          y: -0.36 * down,
          z: spot.z,
          tall: 1 - down * 0.2,
          colour,
        })
      }
      if (!brush.isFull) return
      // Dust of the work, all around its foot, for as long as it grows.
      for (let i = 0; i < 16; i++) {
        const life = during(ms, START - 60 + i * 40, 520)
        if (life <= 0 || life >= 1) continue
        const turn = i * 2.4
        const far = 0.2 + life * 0.16
        brush.puff(
          spot.x + Math.cos(turn) * far,
          0.04 + life * 0.13,
          spot.z + Math.sin(turn) * far * 0.85,
          0.13 + life * 0.2,
          dustOf(brush),
          0.42 * (1 - life) * clamp(life * 7)
        )
      }
      dust(brush, spot, ms - TOP + 30, 1.35, corner)
      mark(brush, spot, ms - START, 0.7)
      const shine = hill(during(ms, TOP - 60, 620))
      brush.puff(spot.x, 0.34, spot.z, 0.95, '#ffc060', 0.2 * shine, true)
    },
  }
}

/** The eye leans to where something happens, and comes back. */
function leanTo(brush: Brush, spot: Spot, ms: number, length: number) {
  if (!brush.isFull) return
  const weight = easeInOut(during(ms, -60, 420)) * (1 - easeInOut(during(ms, length, 480)))
  if (weight > (brush.lean?.weight ?? 0)) brush.lean = { ...spot, weight }
}

// ---- The robber ----

/** Along the borders of the land, where the roads run: around the houses, if it is not far. */
function pathOf(brush: Brush, from: Hex, to: Hex): (Spot & { y: number })[] {
  const { map, cornerSpots, hexSpots, robberSpot } = brush.world
  const goal = robberSpot(to)
  const start = robberSpot(from)
  const apart = (a: Spot, b: Spot) => Math.hypot(a.x - b.x, a.z - b.z)
  const cost = new Map<Corner, number>()
  const before = new Map<Corner, Corner>()
  const open = new Set<Corner>()
  for (const corner of map.hexes[from].corners) {
    cost.set(corner, apart(start, cornerSpots[corner]))
    open.add(corner)
  }
  const house = (corner: Corner) => (brush.view.buildings[corner] ? 0.9 : 0)
  while (open.size > 0) {
    const next = [...open].reduce((a, b) => (cost.get(a)! <= cost.get(b)! ? a : b))
    open.delete(next)
    for (const corner of map.corners[next].neighbours) {
      const total = cost.get(next)! + 1 + house(corner)
      if (total >= (cost.get(corner) ?? Infinity)) continue
      cost.set(corner, total)
      before.set(corner, next)
      open.add(corner)
    }
  }
  // They stand beside the number: coming from its other side they would walk over it.
  const total = (corner: Corner) =>
    cost.get(corner)! +
    apart(cornerSpots[corner], goal) +
    (cornerSpots[corner].x > hexSpots[to].x - 0.3 ? 1.5 : 0)
  let step: Corner | undefined = map.hexes[to].corners.reduce((a, b) =>
    total(a) <= total(b) ? a : b
  )
  const corners: Corner[] = []
  while (step !== undefined) {
    corners.unshift(step)
    step = before.get(step)
  }
  return [
    { ...start, y: 0 },
    ...corners.map(corner => ({
      ...cornerSpots[corner],
      y: brush.view.buildings[corner] ? 0.56 : 0.06,
    })),
    { ...goal, y: 0 },
  ]
}

/** A round way through all points, read by its length. */
function wayThrough(points: (Spot & { y: number })[]) {
  const last = points.length - 1
  const at = (i: number) => points[clamp(i, 0, last)]
  const curve = (t: number) => {
    const i = Math.min(last - 1, Math.floor(t))
    const u = t - i
    const [p, q, r, s] = [at(i - 1), at(i), at(i + 1), at(i + 2)]
    const of = (axis: 'x' | 'y' | 'z') =>
      0.5 *
      (2 * q[axis] +
        (r[axis] - p[axis]) * u +
        (2 * p[axis] - 5 * q[axis] + 4 * r[axis] - s[axis]) * u * u +
        (3 * q[axis] - p[axis] - 3 * r[axis] + s[axis]) * u ** 3)
    return { x: of('x'), y: Math.max(0, of('y')), z: of('z') }
  }
  const PIECES = 80
  const samples = Array.from({ length: PIECES + 1 }, (_, i) => curve((i / PIECES) * last))
  const lengths = [0]
  for (let i = 1; i <= PIECES; i++) {
    const [a, b] = [samples[i - 1], samples[i]]
    lengths.push(lengths[i - 1] + Math.hypot(b.x - a.x, b.z - a.z))
  }
  const length = lengths[PIECES]
  return {
    length,
    point(part: number) {
      const wanted = part * length
      let i = lengths.findIndex(so => so >= wanted)
      if (i <= 0) i = 1
      const share = (wanted - lengths[i - 1]) / Math.max(1e-6, lengths[i] - lengths[i - 1])
      const [a, b] = [samples[i - 1], samples[i]]
      return {
        x: mix(a.x, b.x, share),
        y: mix(a.y, b.y, share),
        z: mix(a.z, b.z, share),
        turn: Math.atan2(b.x - a.x, b.z - a.z),
      }
    },
  }
}

const BLOCKED = 0.58
const BLOCKED_TOKEN = 0.7

/** The land they leave gets its light back, and the one they reach loses it. */
function shadeOf(brush: Brush, from: Hex, to: Hex, left: number, reached: number) {
  if (left < 1) {
    brush.lift(`hex-${from}`, { shade: mix(BLOCKED, 1, left) })
    brush.lift(`token-${from}`, { shade: mix(BLOCKED_TOKEN, 1, left) })
  }
  if (reached < 1) {
    brush.lift(`hex-${to}`, { shade: mix(1, BLOCKED, reached) })
    brush.lift(`token-${to}`, { shade: mix(1, BLOCKED_TOKEN, reached) })
  }
}

/** Where the flame of the lantern is on the model of the robber. */
const LAMP = { x: -0.063, y: 0.21, z: 0.106 }

/** The lantern and the light it throws around. By day one hardly sees it; by night it is the scene. */
function lantern(
  brush: Brush,
  at: Spot & { y: number },
  turn: number,
  size: number,
  ms: number,
  power: number
) {
  if (power <= 0) return
  const flicker = 1 + Math.sin(ms * 0.031) * 0.07 + Math.sin(ms * 0.073 + 1) * 0.05
  const strong = (brush.isNight ? 1 : 0.55) * power * flicker
  const [sin, cos] = [Math.sin(turn), Math.cos(turn)]
  const flame = {
    x: at.x + (LAMP.x * cos + LAMP.z * sin) * size,
    y: at.y + LAMP.y * size,
    z: at.z + (LAMP.z * cos - LAMP.x * sin) * size,
  }
  // A little before and above the flame, so that the robber's own front is lit too.
  brush.light({ x: flame.x, y: flame.y + 0.16, z: flame.z + 0.1 }, 2.3 * strong, 3.6)
  // The glow is behind them: from the front one sees a dark figure against its own light.
  brush.puff(
    at.x,
    at.y + 0.3 * size,
    at.z - 0.35 * size,
    1.25 * size,
    '#ff8a2a',
    0.25 * strong,
    true
  )
  brush.puff(flame.x, flame.y, flame.z, 0.4 * size, '#ff8a2a', 0.25 * strong, true)
  brush.puff(flame.x, flame.y, flame.z, 0.17 * size, '#ffd27a', 0.85 * strong, true)
  brush.patch(at.x, 0.05, at.z, 0.8, '#ff8f2e', (brush.isFull ? 0.12 : 0.34) * strong, true)
}

function robber(brush: Brush, from: Hex, to: Hex, own: boolean): Movement {
  const goal = { ...brush.world.robberSpot(to), y: 0 }
  if (own) {
    const landed = settle(brush, 'robber', goal, 1.3)
    return {
      length: 1000,
      draw(ms) {
        landed.draw(ms)
        shadeOf(brush, from, to, easeOut(during(ms, 0, 350)), easeInOut(during(ms, 130, 600)))
        lantern(brush, goal, 0, 1, ms, 1 - easeInOut(during(ms, 450, 550)))
      },
    }
  }
  const way = wayThrough(pathOf(brush, from, to))
  const walk = walkTime(way.length)
  const steps = Math.max(3, Math.round(way.length / 0.42))
  // On a phone they are larger while they walk: this is what everybody looks at.
  const tallest = brush.readable(goal, 0.6, 54, 2.1)
  return {
    length: walk + 1000,
    draw(ms) {
      // They start slowly, hurry, and stop.
      const t = during(ms, 0, walk)
      const part = mix(t, easeInOut(t), 0.55)
      const { x, y, z, turn } = way.point(part)
      const pace = part * steps
      const moving = hill(t) ** 0.4
      const step = Math.abs(Math.sin(pace * Math.PI))
      // At the end they turn to whoever looks at them.
      const facing = wrap(turn) * (1 - easeInOut(during(ms, walk - 60, 260)))
      const stop = hill(during(ms, walk - 30, 200))
      // The hall holds its breath while they are on their way.
      const hush = easeInOut(during(ms, 0, 320)) * (1 - easeInOut(during(ms, walk + 250, 600)))
      brush.dim(1 - (brush.isNight ? 0.3 : 0.14) * hush)
      const grown = easeOut(during(ms, 0, 200)) * (1 - easeInOut(during(ms, walk - 80, 320)))
      const size = mix(1, tallest, grown)
      brush.lift('robber', {
        x: x - goal.x,
        y: y + step * 0.075 * moving,
        z: z - goal.z,
        turn: facing,
        lean: 0.2 * moving,
        roll: Math.sin(pace * Math.PI) * 0.13 * moving,
        tall: 1 - stop * 0.09,
        scale: size,
      })
      lantern(
        brush,
        { x, y: y + step * 0.075 * moving, z },
        facing,
        size,
        ms,
        easeOut(during(ms, 0, 260)) * (1 - easeInOut(during(ms, walk + 380, 600)))
      )
      brush.patch(x, 0.03, z, 0.2 * size, '#140b05', 0.45)
      // A little dust stays where each foot came down.
      for (let i = Math.max(1, Math.floor(pace) - 4); brush.isFull && i <= pace; i++) {
        const old = (pace - i) / 4
        const foot = way.point(i / steps)
        brush.puff(foot.x, foot.y + 0.03, foot.z, 0.09 + old * 0.12, dustOf(brush), 0.3 * (1 - old))
      }
      shadeOf(brush, from, to, easeOut(during(ms, 60, 420)), easeInOut(during(ms, walk - 120, 480)))
      leanTo(brush, goal, ms - walk * 0.35, walk * 0.65 + 150)
      dust(brush, goal, ms - walk, 0.7, to)
    },
  }
}

/** The short way around. */
const wrap = (turn: number) => Math.atan2(Math.sin(turn), Math.cos(turn))

// ---- The longest route ----

/** A knock runs along all roads of the new holder. */
function route(brush: Brush, seat: Seat): Movement {
  const { roads } = brush.view
  const { map, edgeSpots } = brush.world
  const own = roads.flatMap((owner, edge) => (owner === seat ? [edge] : []))
  // In the order of the way, from one of its ends.
  const near = (edge: number) => map.edges[edge].neighbours.filter(other => own.includes(other))
  const first = own.find(edge => near(edge).length === 1) ?? own[0]
  const order: number[] = first === undefined ? [] : [first]
  for (const edge of order)
    for (const other of near(edge)) if (!order.includes(other)) order.push(other)
  const GAP = Math.min(60, 520 / Math.max(1, order.length))
  return {
    length: order.length * GAP + 420,
    draw(ms) {
      order.forEach((edge, index) => {
        const up = hill(during(ms, index * GAP, 320))
        if (up <= 0) return
        brush.lift(`edge-${edge}`, { y: up * 0.13 })
        const { x, z } = edgeSpots[edge]
        brush.patch(x, 0.03, z, 0.5, '#ffcf74', 0.4 * up, true)
      })
    },
  }
}
