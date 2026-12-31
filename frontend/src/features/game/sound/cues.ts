/**
 * Which sounds a move has, and when. They follow what is seen: the times come from the scenes of the
 * flat board (motion/scenes.ts) or from the story of the 3D table (board3d/motion/story.ts).
 *
 * A sound depends only on what kind of thing happened, never on what it was: a hidden theft sounds
 * as one that the viewer sees, every bought card alike, and the dice sound before they can be read
 * whatever they show.
 */
import { layoutOf } from '@/features/board/geometry'
import { TIME as TABLE, walkTime, type storyOf } from '@/features/board3d/motion/story'
import { partsOf } from '@/features/expansions/registry'
import type { Board, GameEvent } from '@/lib/engine/contract'
import { cardDelay, TIME as FLAT, type Scene } from '../motion/scenes'
import type { Cue } from './player'

type Story = ReturnType<typeof storyOf>

/** What the physics of a throw says: frames of both dice, and when they hit each other. */
interface Throw {
  frames: Float32Array
  count: number
  knocks: { time: number; speed: number }[]
}
/** Numbers of one die in a frame, and frames in a second: board3d/dice/physics.ts. */
const POSE = 7
const PER_SECOND = 60
/** So much faster upwards from one frame to the next is a hit on the table. */
const HIT = 3
/** The hardest hit of a throw is about this fast. */
const HARDEST = 26

const DICE = ['die-1', 'die-2', 'die-3'] as const

/** Every time that a die really touches the wood or the other die in this throw. */
export function knocksOf({ frames, count, knocks }: Throw): Cue[] {
  const hits = knocks.map(({ time, speed }) => ({ at: time * 1000, speed, die: 2 }))
  for (const die of [0, 1]) {
    const height = (frame: number) => frames[(frame * 2 + die) * POSE + 1]
    for (let frame = 1; frame < count - 1; frame++) {
      const before = (height(frame) - height(frame - 1)) * PER_SECOND
      const after = (height(frame + 1) - height(frame)) * PER_SECOND
      const speed = after - before
      if (before < 0 && speed > HIT) hits.push({ at: (frame / PER_SECOND) * 1000, speed, die })
    }
  }
  let last = -Infinity
  return hits
    .sort((a, b) => a.at - b.at)
    .flatMap(({ at, speed, die }, index) => {
      // Closer together it is a rattle, and no ear counts them.
      if (at - last < 32) return []
      last = at
      const strength = Math.min(1, 0.18 + 0.82 * Math.sqrt(speed / HARDEST))
      return [{ sound: DICE[die], at, strength, rate: 0.94 + ((index * 7) % 5) * 0.03 }]
    })
}

/** The dice of the flat board fall one after the other, and rock once. */
const FLAT_DICE: Cue[] = [
  { sound: 'die-1', at: 90 },
  { sound: 'die-2', at: 90 + FLAT.secondDie, strength: 0.9 },
  { sound: 'die-3', at: 225, strength: 0.4 },
  { sound: 'die-1', at: 290, strength: 0.25, rate: 1.08 },
]

/** Cards that come down, one after the other. More than a few sound as a few. */
function dealt(times: number[]): Cue[] {
  let last = -Infinity
  return [...times]
    .sort((a, b) => a - b)
    .filter(at => {
      if (at - last < 90) return false
      last = at
      return true
    })
    .slice(0, 5)
    .map((at, index) => ({
      sound: index % 2 ? 'deal-2' : 'deal-1',
      at: Math.max(0, at - 85),
      strength: 0.9 - index * 0.1,
      rate: 1 + index * 0.02,
    }))
}

/** The sound of cards that change hands, and how long after they leave it begins. */
function handling(event: GameEvent): { sound: Cue['sound']; after: number } | null {
  switch (event.type) {
    case 'theft_seen':
    case 'theft_hidden':
    case 'monopoly_taken':
      return { sound: 'take', after: 0 }
    case 'cards_discarded':
      return { sound: 'discard', after: 380 }
    case 'supply_traded':
    case 'trade_completed':
      return { sound: 'trade', after: 240 }
    case 'development_bought_seen':
    case 'development_bought_hidden':
      return { sound: 'buy', after: 0 }
    default:
      return null
  }
}

/** On the flat board: the scenes, and what has none because the table simply changes. */
export function flatCues(scenes: Scene[], events: GameEvent[]): Cue[] {
  const cues: Cue[] = []
  const arrivals: number[] = []
  const isPlayed = events.some(({ type }) => type === 'development_played')
  const isTheft = events.some(({ type }) => type === 'theft_seen' || type === 'theft_hidden')
  for (const scene of scenes) {
    if (scene.kind === 'dice') cues.push(...FLAT_DICE)
    if (scene.kind === 'card' && !isTheft)
      arrivals.push(cardDelay(scene.order, scene.afterDice) + FLAT.card * 0.88)
    if (scene.kind === 'award') cues.push({ sound: 'award', at: FLAT.award * 0.85 })
    if (scene.kind === 'victory') cues.push({ sound: 'victory', at: 0 })
  }
  // It falls fast at first, and its own player only sees it settle.
  const isOwn = scenes.some(scene => scene.kind === 'piece' && scene.own)
  const stands = isOwn ? 20 : 100
  for (const event of events) {
    const handled = handling(event)
    if (handled) cues.push({ sound: handled.sound, at: isPlayed ? 420 : isTheft ? 140 : 0 })
    if (event.type === 'road_built') cues.push({ sound: 'road', at: stands })
    if (event.type === 'settlement_built') cues.push({ sound: 'settlement', at: stands })
    if (event.type === 'city_built') cues.push({ sound: 'city', at: stands })
    if (event.type === 'robber_moved') cues.push({ sound: 'robber', at: 0 })
    if (event.type === 'development_played') cues.push({ sound: 'play', at: 0 })
    if (event.type === 'year_of_plenty_taken') arrivals.push(520, 640)
    if (event.type === 'expansion' || event.type === 'expansion_secret')
      cues.push(...expansionCues(event, stands))
  }
  return [...cues, ...dealt(arrivals)]
}

/** What an expansion says that its event sounds like. */
function expansionCues(
  { event }: Extract<GameEvent, { type: 'expansion' | 'expansion_secret' }>,
  at: number
): Cue[] {
  const sound = partsOf(event).sound?.of(event)
  return sound ? [{ sound, at }] : []
}

/** On the 3D table. `isFull`: with all its details, where a road is laid plank by plank. */
export function tableCues(
  board: Board,
  { acts, papers }: Pick<Story, 'acts' | 'papers'>,
  events: GameEvent[],
  thrown: Throw | null,
  isFull: boolean
): Cue[] {
  const cues: Cue[] = []
  const arrivals: number[] = []
  for (const act of acts) {
    if (act.kind === 'roll') cues.push(...(thrown ? knocksOf(thrown) : FLAT_DICE))
    if (act.kind === 'harvest') {
      const first = act.at + TABLE.rise + TABLE.hang + TABLE.fly
      const gap = Math.min(TABLE.row, TABLE.longestRow / Math.max(1, act.goods.length - 1))
      arrivals.push(...act.goods.map((_, index) => first + index * gap))
    }
    if (act.kind === 'victory') cues.push({ sound: 'victory', at: TABLE.victory * 0.4 - 1470 })
    if (act.kind === 'build') cues.push(...builtCues(act, isFull))
    if (act.kind === 'robber') {
      // Theirs is a walk over the land, around the houses. The own one stands there already.
      const [from, to] = [act.from, act.to].map(id => layoutOf(board).hexCentres[id])
      const way = Math.hypot(to.x - from.x, to.y - from.y) * 1.1
      const stands = act.own ? TABLE.built.own : walkTime(way)
      if (!act.own) cues.push({ sound: 'drag', at: Math.max(0, stands - 440) })
      cues.push({ sound: 'robber', at: stands })
    }
  }
  const cards = papers.filter(paper => paper.kind === 'card')
  for (const event of events) {
    const handled = handling(event)
    if (handled && cards.length > 0)
      cues.push({ sound: handled.sound, at: cards[0].at + handled.after })
    if (event.type === 'year_of_plenty_taken')
      arrivals.push(...cards.map(({ at }) => at + TABLE.card * 0.88))
    // What it puts on the table stands there at once.
    if (event.type === 'expansion') cues.push(...expansionCues(event, 0))
  }
  for (const paper of papers) {
    if (paper.kind === 'played') cues.push({ sound: 'play', at: paper.at })
    if (paper.kind === 'award') cues.push({ sound: 'award', at: paper.at + TABLE.award * 0.85 })
  }
  return [...cues, ...dealt(arrivals)]
}

function builtCues(
  { at, own, built }: Extract<Story['acts'][number], { kind: 'build' }>,
  isFull: boolean
): Cue[] {
  const { piece } = built
  if (own) return [{ sound: piece, at: at + TABLE.built.own }]
  if (piece === 'road') {
    if (!isFull) return [{ sound: 'road', at: at + 210 }]
    // Five planks, each with its own small knock.
    return [0, 1, 2, 3, 4].map(plank => ({
      sound: 'plank',
      at: at + plank * 95 + 190,
      strength: 0.6 + plank * 0.1,
      rate: 0.96 + ((plank * 3) % 5) * 0.03,
    }))
  }
  // The last of the three knocks of a city is its roof, when the walls are up.
  return [{ sound: piece, at: at + TABLE.built[piece] - (piece === 'city' ? 235 : 0) }]
}

/** With reduced motion nothing falls or flies: one short sound for each thing, close to its moment. */
export function quietCues(cues: Cue[]): Cue[] {
  const seen = new Set<string>()
  return cues.flatMap(cue => {
    const kind = cue.sound.replace(/-\d$/, '')
    if (seen.has(kind) || kind === 'drag') return []
    seen.add(kind)
    return [{ ...cue, at: Math.min(cue.at, kind === 'die' ? 0 : 220) }]
  })
}
