/**
 * Two dice thrown on a table: a small rigid body solver, for cubes only.
 *
 * It knows nothing about numbers on faces: roll.ts turns each cube so that the face which ends up
 * is the right one. Here one unit is the side of a die, the table is y = 0, and the dice fly
 * towards -Z.
 *
 * It uses only + - * / and Math.sqrt, which every browser computes to the last bit alike. So a
 * throw is one seed, and a seed that was judged good (assets/src3d/dice/throws.ts) is good
 * everywhere. Do not use Math.sin and its like here.
 */

/** Numbers of one die in a frame: place (x, y, z) and turn (x, y, z, w). */
export const POSE = 7
export const FRAMES_PER_SECOND = 60

const STEPS_PER_FRAME = 4
const DT = 1 / (FRAMES_PER_SECOND * STEPS_PER_FRAME)
/** No throw needs longer, in seconds. */
const LONGEST = 1
const GRAVITY = 150
const ROUND = 0.09 // radius of the edges
const INNER = 0.5 - ROUND
const INVERSE_INERTIA = 6 // of a cube with side 1 and mass 1, the same about every axis
const TABLE = { bounce: 0.36, grip: 0.42 }
const KNOCK = { bounce: 0.55, grip: 0.2 }
const PASSES = 6

type Vec = [number, number, number]

interface Body {
  at: Vec
  speed: Vec
  /** x, y, z, w */
  turn: [number, number, number, number]
  spin: Vec
}

interface Contact {
  a: Body
  /** Nothing for the table. */
  b: Body | null
  fromA: Vec
  fromB: Vec
  /** From b to a. */
  normal: Vec
  target: number
  grip: number
  pushed: number
  rubbed: Vec
}

export interface Throw {
  /** Poses of both dice for each frame, one after the other. */
  frames: Float32Array
  count: number
  /** When both dice lie still, in seconds. */
  length: number
  /** Every time that the dice hit each other: when, and how fast. */
  knocks: { time: number; speed: number }[]
}

/** The same row of numbers for the same seed (mulberry32). */
export function random(seed: number): () => number {
  let state = seed | 0
  return () => {
    state = (state + 0x6d2b79f5) | 0
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state)
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296
  }
}

const dot = (a: Vec, b: Vec) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const cross = (a: Vec, b: Vec): Vec => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
]

/** The axes of a body, in the world. */
function axes([x, y, z, w]: Body['turn']): [Vec, Vec, Vec] {
  return [
    [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)],
    [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)],
    [2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)],
  ]
}

const corners: Vec[] = []
/** Corners, and the middles of the edges: what a die can hit the other one with. */
const knobs: Vec[] = []
for (const x of [-1, 0, 1])
  for (const y of [-1, 0, 1])
    for (const z of [-1, 0, 1]) {
      const flat = (x ? 0 : 1) + (y ? 0 : 1) + (z ? 0 : 1)
      const point: Vec = [x * INNER, y * INNER, z * INNER]
      if (flat === 0) corners.push(point)
      if (flat < 2) knobs.push(point)
    }

function start(seed: number): [Body, Body] {
  const next = random(seed)
  const between = (low: number, high: number) => low + (high - low) * next()
  const body = (side: number): Body => {
    const turn: Body['turn'] = [between(-1, 1), between(-1, 1), between(-1, 1), between(-1, 1)]
    const size = Math.sqrt(turn.reduce((sum, part) => sum + part * part, 1e-9))
    const forward = between(22, 34)
    return {
      at: [side * between(0.8, 1.5), between(2.4, 4.6), between(-0.7, 0.7)],
      speed: [-side * between(0.5, 5), between(-6, 5), -forward],
      turn: turn.map(part => part / size) as Body['turn'],
      // Mostly the way it flies, as from an open hand.
      spin: [-forward * between(0.4, 1.1), between(-12, 12), between(-14, 14)],
    }
  }
  return [body(-1), body(1)]
}

/** How fast the point of contact of a moves away from b. */
function relative({ a, b, fromA, fromB }: Contact): Vec {
  const own = cross(a.spin, fromA)
  const other = b ? cross(b.spin, fromB) : [0, 0, 0]
  return [0, 1, 2].map(i => a.speed[i] + own[i] - (b ? b.speed[i] + other[i] : 0)) as Vec
}

function push({ a, b, fromA, fromB }: Contact, impulse: Vec) {
  const turnA = cross(fromA, impulse)
  const turnB = cross(fromB, impulse)
  for (let i = 0; i < 3; i++) {
    a.speed[i] += impulse[i]
    a.spin[i] += turnA[i] * INVERSE_INERTIA
    if (!b) continue
    b.speed[i] -= impulse[i]
    b.spin[i] -= turnB[i] * INVERSE_INERTIA
  }
}

/** What an impulse of 1 along this direction changes in the speed there. */
function give({ b, fromA, fromB }: Contact, along: Vec): number {
  const armA = cross(fromA, along)
  const armB = cross(fromB, along)
  return 1 + INVERSE_INERTIA * dot(armA, armA) + (b ? 1 + INVERSE_INERTIA * dot(armB, armB) : 0)
}

function touch(
  a: Body,
  b: Body | null,
  point: Vec,
  normal: Vec,
  depth: number,
  { bounce, grip }: typeof TABLE
): Contact {
  const contact: Contact = {
    a,
    b,
    fromA: [point[0] - a.at[0], point[1] - a.at[1], point[2] - a.at[2]],
    fromB: b ? [point[0] - b.at[0], point[1] - b.at[1], point[2] - b.at[2]] : [0, 0, 0],
    normal,
    target: 0,
    grip,
    pushed: 0,
    rubbed: [0, 0, 0],
  }
  const closing = -dot(relative(contact), normal)
  const apart = Math.max(0, depth - 0.004) * 25
  contact.target = Math.max(closing > 2 ? closing * bounce : 0, apart)
  return contact
}

function onTable(body: Body): Contact[] {
  if (body.at[1] > 0.9) return []
  const [x, y, z] = axes(body.turn)
  const found: Contact[] = []
  for (const corner of corners) {
    const height = body.at[1] + corner[0] * x[1] + corner[1] * y[1] + corner[2] * z[1] - ROUND
    if (height > 0) continue
    const point: Vec = [
      body.at[0] + corner[0] * x[0] + corner[1] * y[0] + corner[2] * z[0],
      height,
      body.at[2] + corner[0] * x[2] + corner[1] * y[2] + corner[2] * z[2],
    ]
    found.push(touch(body, null, point, [0, 1, 0], -height, TABLE))
  }
  return found
}

/** Where the corners and edges of a are inside b. */
function onDie(a: Body, b: Body): Contact[] {
  const apart: Vec = [a.at[0] - b.at[0], a.at[1] - b.at[1], a.at[2] - b.at[2]]
  if (dot(apart, apart) > 3) return []
  const own = axes(a.turn)
  const other = axes(b.turn)
  const found: Contact[] = []
  for (const knob of knobs) {
    const world = [0, 1, 2].map(
      i => a.at[i] + knob[0] * own[0][i] + knob[1] * own[1][i] + knob[2] * own[2][i]
    ) as Vec
    const reach: Vec = [world[0] - b.at[0], world[1] - b.at[1], world[2] - b.at[2]]
    const inside = other.map(axis => dot(reach, axis)) as Vec
    const beyond = inside.map(part => part - Math.max(-INNER, Math.min(INNER, part))) as Vec
    const gap = Math.sqrt(dot(beyond, beyond))
    if (gap >= 2 * ROUND) continue
    let out: Vec
    let depth: number
    if (gap > 1e-6) {
      out = beyond.map(part => part / gap) as Vec
      depth = 2 * ROUND - gap
    } else {
      const far = inside.map(Math.abs)
      const axis = far.indexOf(Math.max(...far))
      out = [0, 0, 0]
      out[axis] = inside[axis] < 0 ? -1 : 1
      depth = 2 * ROUND + INNER - far[axis]
    }
    const normal = [0, 1, 2].map(
      i => out[0] * other[0][i] + out[1] * other[1][i] + out[2] * other[2][i]
    ) as Vec
    const point = world.map((part, i) => part - normal[i] * ROUND) as Vec
    found.push(touch(a, b, point, normal, depth, KNOCK))
  }
  return found
}

function settle(contacts: Contact[]) {
  for (let pass = 0; pass < PASSES; pass++) {
    for (const contact of contacts) {
      const { normal } = contact
      const speed = dot(relative(contact), normal)
      const wanted = (contact.target - speed) / give(contact, normal)
      const pushed = Math.max(0, contact.pushed + wanted)
      const more = pushed - contact.pushed
      contact.pushed = pushed
      push(contact, normal.map(part => part * more) as Vec)

      const slip = relative(contact)
      const away = dot(slip, normal)
      const along = slip.map((part, i) => part - normal[i] * away) as Vec
      const slide = Math.sqrt(dot(along, along))
      if (slide < 1e-9) continue
      const ease = 1 / give(contact, along.map(part => part / slide) as Vec)
      const rubbed = contact.rubbed.map((part, i) => part - along[i] * ease) as Vec
      const size = Math.sqrt(dot(rubbed, rubbed))
      const most = contact.grip * contact.pushed
      const kept = size > most ? most / size : 1
      const change = rubbed.map((part, i) => part * kept - contact.rubbed[i]) as Vec
      contact.rubbed = rubbed.map(part => part * kept) as Vec
      push(contact, change)
    }
  }
}

function move(body: Body) {
  const [x, y, z, w] = body.turn
  const [sx, sy, sz] = body.spin
  const half = DT / 2
  const turn: Body['turn'] = [
    x + half * (sx * w + sy * z - sz * y),
    y + half * (sy * w + sz * x - sx * z),
    z + half * (sz * w + sx * y - sy * x),
    w - half * (sx * x + sy * y + sz * z),
  ]
  const size = Math.sqrt(turn.reduce((sum, part) => sum + part * part, 0))
  body.turn = turn.map(part => part / size) as Body['turn']
  for (let i = 0; i < 3; i++) body.at[i] += body.speed[i] * DT
}

const isStill = ({ at, speed, spin, turn }: Body) =>
  dot(speed, speed) < 0.12 &&
  dot(spin, spin) < 0.12 &&
  at[1] < 0.52 &&
  axes(turn).some(axis => Math.abs(axis[1]) > 0.9995)

export function simulate(seed: number): Throw {
  const dice = start(seed)
  const most = Math.round(LONGEST * FRAMES_PER_SECOND)
  const frames = new Float32Array((most + 1) * 2 * POSE)
  const knocks: Throw['knocks'] = []
  let count = 0
  const record = () => {
    dice.forEach((die, i) => frames.set([...die.at, ...die.turn], (count * 2 + i) * POSE))
    count++
  }
  record()
  while (count <= most) {
    for (let step = 0; step < STEPS_PER_FRAME; step++) {
      for (const die of dice) die.speed[1] -= GRAVITY * DT
      const [a, b] = dice
      const between = [...onDie(a, b), ...onDie(b, a)]
      const hit = Math.max(0, ...between.map(contact => -dot(relative(contact), contact.normal)))
      if (hit > 2) knocks.push({ time: count / FRAMES_PER_SECOND, speed: hit })
      settle([...between, ...onTable(a), ...onTable(b)])
      dice.forEach(move)
    }
    record()
    if (dice.every(isStill)) break
  }
  return { frames, count, length: (count - 1) / FRAMES_PER_SECOND, knocks }
}
