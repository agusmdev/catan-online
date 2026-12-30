/**
 * The lesson as one game: which board, which dice, what the rivals do and what the learner is asked
 * for. The rules engine plays all of it. Where many turns pass between two steps, `change` gives the
 * cards that those turns would have given; the pieces still go on the board as moves.
 */
import {
  BOARD,
  RESOURCE_VALUES,
  type Corner,
  type DevelopmentCard,
  type Edge,
  type Hex,
  type Move,
  type ResourceCounts,
  type Seat,
  type SeatView,
  type State,
} from '@/lib/engine/contract'
import { NO_RESOURCES, sameResources } from '@/features/game/hand/resources'

export const YOU: Seat = 0
const FIRST_RIVAL: Seat = 1
const SECOND_RIVAL: Seat = 2

/** What happens without the learner: a move, or a change between two scenes. */
export type Event =
  | { type: 'move'; seat: Seat; move: Move; random?: string }
  | { type: 'change'; change: (state: State) => State }

export type StepId =
  | 'goal'
  | 'first_settlement'
  | 'first_road'
  | 'second_settlement'
  | 'second_road'
  | 'roll'
  | 'production'
  | 'road'
  | 'end_turn'
  | 'roll_again'
  | 'offer'
  | 'close'
  | 'settlement'
  | 'supply'
  | 'city'
  | 'seven'
  | 'discard'
  | 'robber'
  | 'steal'
  | 'buy'
  | 'wait'
  | 'knight'
  | 'chase'
  | 'longest_road'
  | 'largest_army'
  | 'end'

export interface Step {
  id: StepId
  /** What "skip" plays, and the kind of move the step asks for. Empty: only something to read. */
  answer: Move[]
  /** Whether a move of that kind is a right one. Without it, only the answer is. */
  accepts?: (move: Move, view: SeatView) => boolean
  /** The step goes on after a right move while this is true. */
  lasts?: (view: SeatView) => boolean
  /** Of all the legal places, only these are offered. */
  places?: readonly (Corner | Edge | Hex)[]
  /** The dice, or the theft, that the learner's own move gets. */
  random?: string
  /** What happens after it. */
  then?: Event[]
}

// ---------------------------------------------------------------------------
// The board
// ---------------------------------------------------------------------------

const word = (value: number) => value.toString(16).padStart(8, '0')

/** The draws of O-RAND-2 that turn `from` into `to`. */
function shuffleTo(from: readonly string[], to: readonly string[]): string {
  const items = [...from]
  let draws = ''
  for (let last = items.length - 1; last > 0; last--) {
    const at = items.lastIndexOf(to[last], last)
    draws += word(at)
    ;[items[last], items[at]] = [items[at], items[last]]
  }
  return draws
}

const times = (count: number, item: string) => Array<string>(count).fill(item)

/** O-RAND-3 and O-RAND-4: the frame, the terrains, where the discs start, the deck. */
export const BOARD_RANDOM = [
  // A 3:1 port two roads from the best corner.
  shuffleTo(['F0', 'F1', 'F2', 'F3', 'F4', 'F5'], ['F0', 'F4', 'F2', 'F3', 'F1', 'F5']),
  shuffleTo(
    [
      ...times(4, 'forest'),
      ...times(3, 'hills'),
      ...times(4, 'pasture'),
      ...times(4, 'fields'),
      ...times(3, 'mountains'),
      'desert',
    ],
    [
      ...['fields', 'forest', 'mountains'],
      ...['hills', 'forest', 'hills', 'fields'],
      ...['pasture', 'fields', 'desert', 'forest', 'hills'],
      ...['mountains', 'forest', 'mountains', 'pasture'],
      ...['fields', 'pasture', 'pasture'],
    ]
  ),
  word(0),
  // The deck: `withCards` puts on top what a scene needs.
  times(24, word(0)).join(''),
].join('')

const dice = (a: number, b: number) => word(a - 1) + word(b - 1)
/** A theft takes the first card of the victim. */
const THEFT = word(0) + word(0)

export const edgeBetween = (a: Corner, b: Corner): Edge => {
  const found = BOARD.edges.find(({ corners }) => corners.includes(a) && corners.includes(b))
  if (!found) throw new Error(`tutorial: no edge ${a}-${b}`)
  return found.edge
}

// Corners and hexes of the story, by what they are for.
const BEST = 34
const COAST = 39
const PORT = 43
const SECOND = 31
/** 8, with a building of each rival. */
const RIVALS_HEX = 7
/** 6, of the learner alone. */
const YOUR_HEX = 13
const NOBODYS_HEX = 1

// ---------------------------------------------------------------------------
// What happens
// ---------------------------------------------------------------------------

const move = (seat: Seat, what: Move, random?: string): Event => ({
  type: 'move',
  seat,
  move: what,
  random,
})
const turnOf = (seat: Seat, a: number, b: number): Event[] => [
  move(seat, { type: 'roll_dice' }, dice(a, b)),
  move(seat, { type: 'end_turn' }),
]
const change = (what: (state: State) => State): Event => ({ type: 'change', change: what })

const cards = (counts: Partial<ResourceCounts>): ResourceCounts => ({ ...NO_RESOURCES, ...counts })

/** So few that a seven asks no rival to discard. */
const RIVAL_CARDS = 5

/**
 * The learner's hand becomes this one, and the rivals have spent what they had over RIVAL_CARDS.
 * Everything goes through the supply.
 */
const withHand = (counts: Partial<ResourceCounts>) =>
  change(state => {
    const next = structuredClone(state)
    next.players.forEach(({ resources: hand }, seat) => {
      let room = RIVAL_CARDS
      for (const resource of RESOURCE_VALUES) {
        const wanted = seat === YOU ? (counts[resource] ?? 0) : Math.min(hand[resource], room)
        room -= wanted
        next.supply[resource] += hand[resource] - wanted
        hand[resource] = wanted
      }
    })
    return next
  })

/** Puts a card on top of the deck. */
const withTopCard = (card: DevelopmentCard) =>
  change(state => {
    const deck = [...state.deck]
    deck.unshift(...deck.splice(deck.indexOf(card), 1))
    return { ...state, deck }
  })

/** Knights of the turns in between: some played, one in the hand. */
const withKnights = (played: number) =>
  change(state => {
    const next = structuredClone(state)
    const you = next.players[YOU]
    const drawn = played + 1 - you.played.knight - you.development.knight
    for (let card = 0; card < drawn; card++) next.deck.splice(next.deck.indexOf('knight'), 1)
    you.played.knight = played
    you.development.knight = 1
    return next
  })

const buildFor = (what: Move, cost: ResourceCounts) => [withHand(cost), move(YOU, what)]

/** Before the lesson: who starts (R-FIRST-1). */
export const OPENING: Event[] = [
  move(YOU, { type: 'roll_first' }, dice(6, 5)),
  move(FIRST_RIVAL, { type: 'roll_first' }, dice(2, 4)),
  move(SECOND_RIVAL, { type: 'roll_first' }, dice(3, 1)),
]

const DISCARDED = cards({ wood: 2, brick: 2 })
/** Four roads in a row grow at these ends. */
const FIFTH_ROADS = [
  edgeBetween(30, 35),
  edgeBetween(35, 40),
  edgeBetween(PORT, 38),
  edgeBetween(PORT, 47),
]

export const STEPS: readonly Step[] = [
  { id: 'goal', answer: [] },

  // The first settlements (rules.md section 6).
  {
    id: 'first_settlement',
    answer: [{ type: 'place_settlement', corner: BEST }],
    places: [BEST, 13, 45],
  },
  {
    id: 'first_road',
    answer: [{ type: 'place_road', edge: edgeBetween(BEST, COAST) }],
    then: [
      move(FIRST_RIVAL, { type: 'place_settlement', corner: 22 }),
      move(FIRST_RIVAL, { type: 'place_road', edge: edgeBetween(17, 22) }),
      move(SECOND_RIVAL, { type: 'place_settlement', corner: 33 }),
      move(SECOND_RIVAL, { type: 'place_road', edge: edgeBetween(27, 33) }),
      move(SECOND_RIVAL, { type: 'place_settlement', corner: 14 }),
      move(SECOND_RIVAL, { type: 'place_road', edge: edgeBetween(10, 14) }),
      move(FIRST_RIVAL, { type: 'place_settlement', corner: 18 }),
      move(FIRST_RIVAL, { type: 'place_road', edge: edgeBetween(13, 18) }),
    ],
  },
  {
    id: 'second_settlement',
    answer: [{ type: 'place_settlement', corner: SECOND }],
    places: [SECOND, 25, 45],
  },
  {
    id: 'second_road',
    answer: [{ type: 'place_road', edge: edgeBetween(SECOND, 36) }],
    places: [edgeBetween(SECOND, 36)],
  },

  // One turn: roll, build, end.
  { id: 'roll', answer: [{ type: 'roll_dice' }], random: dice(2, 3) },
  { id: 'production', answer: [] },
  { id: 'road', answer: [{ type: 'build_road', edge: edgeBetween(COAST, PORT) }] },
  {
    id: 'end_turn',
    answer: [{ type: 'end_turn' }],
    then: [...turnOf(FIRST_RIVAL, 2, 4), ...turnOf(SECOND_RIVAL, 5, 6)],
  },

  // Trade, a settlement, a city.
  { id: 'roll_again', answer: [{ type: 'roll_dice' }], random: dice(4, 6) },
  {
    id: 'offer',
    answer: [{ type: 'offer_trade', give: cards({ wood: 1 }), get: cards({ brick: 1 }) }],
    then: [
      move(SECOND_RIVAL, {
        type: 'decline_trade',
        turn: 4,
        give: cards({ wood: 1 }),
        get: cards({ brick: 1 }),
      }),
      move(FIRST_RIVAL, {
        type: 'accept_trade',
        turn: 4,
        give: cards({ wood: 1 }),
        get: cards({ brick: 1 }),
      }),
    ],
  },
  {
    id: 'close',
    answer: [
      {
        type: 'confirm_trade',
        seat: FIRST_RIVAL,
        give: cards({ wood: 1 }),
        get: cards({ brick: 1 }),
      },
    ],
  },
  {
    id: 'settlement',
    answer: [{ type: 'build_settlement', corner: PORT }],
    then: [
      move(YOU, { type: 'end_turn' }),
      ...turnOf(FIRST_RIVAL, 4, 6),
      ...turnOf(SECOND_RIVAL, 2, 3),
      move(YOU, { type: 'roll_dice' }, dice(2, 4)),
      withHand({ wood: 3, wheat: 1, ore: 3 }),
    ],
  },
  { id: 'supply', answer: [{ type: 'trade_supply', give: 'wood', rate: 3, get: 'wheat' }] },
  {
    id: 'city',
    answer: [{ type: 'build_city', corner: BEST }],
    then: [
      move(YOU, { type: 'end_turn' }),
      ...turnOf(FIRST_RIVAL, 5, 3),
      ...turnOf(SECOND_RIVAL, 6, 5),
      withHand({ wood: 3, brick: 2, wool: 1, wheat: 1, ore: 1 }),
    ],
  },

  // The seven.
  { id: 'seven', answer: [{ type: 'roll_dice' }], random: dice(3, 4) },
  {
    id: 'discard',
    answer: [{ type: 'discard', cards: DISCARDED }],
    // What is left must still pay for a development card.
    accepts: (tried, { own }) =>
      tried.type === 'discard' &&
      (['wool', 'wheat', 'ore'] as const).every(
        resource => own.resources[resource] > tried.cards[resource]
      ),
  },
  {
    id: 'robber',
    answer: [{ type: 'move_robber', hex: RIVALS_HEX }],
    places: [RIVALS_HEX, YOUR_HEX, NOBODYS_HEX],
  },
  {
    id: 'steal',
    answer: [{ type: 'steal', seat: FIRST_RIVAL }],
    accepts: () => true,
    random: THEFT,
    then: [withTopCard('knight')],
  },

  // Development cards.
  { id: 'buy', answer: [{ type: 'buy_development' }] },
  {
    id: 'wait',
    answer: [{ type: 'end_turn' }],
    then: [
      move(FIRST_RIVAL, { type: 'roll_dice' }, dice(1, 6)),
      move(FIRST_RIVAL, { type: 'move_robber', hex: YOUR_HEX }, THEFT),
      move(FIRST_RIVAL, { type: 'end_turn' }),
      ...turnOf(SECOND_RIVAL, 4, 5),
    ],
  },
  { id: 'knight', answer: [{ type: 'play_knight' }] },
  {
    id: 'chase',
    answer: [
      { type: 'move_robber', hex: RIVALS_HEX },
      { type: 'steal', seat: FIRST_RIVAL },
    ],
    lasts: view => view.public.phase.type === 'steal',
    accepts: (tried, view) =>
      tried.type === 'steal' ||
      (tried.type === 'move_robber' &&
        BOARD.hexes[tried.hex].corners.every(
          corner => view.public.buildings[corner]?.seat !== YOU
        )),
    random: THEFT,
    then: [
      // Many turns later: three cities, four roads in a row and two Knights on the table.
      move(YOU, { type: 'roll_dice' }, dice(1, 1)),
      ...buildFor({ type: 'build_city', corner: PORT }, BOARD.costs.city),
      ...buildFor({ type: 'build_city', corner: SECOND }, BOARD.costs.city),
      ...buildFor({ type: 'build_road', edge: edgeBetween(29, BEST) }, BOARD.costs.road),
      ...buildFor({ type: 'build_road', edge: edgeBetween(29, 35) }, BOARD.costs.road),
      move(YOU, { type: 'end_turn' }),
      ...turnOf(FIRST_RIVAL, 1, 1),
      ...turnOf(SECOND_RIVAL, 1, 1),
      withKnights(2),
      move(YOU, { type: 'roll_dice' }, dice(1, 1)),
      withHand(BOARD.costs.road),
    ],
  },

  // The awards and the end.
  {
    id: 'longest_road',
    answer: [{ type: 'build_road', edge: FIFTH_ROADS[0] }],
    accepts: tried => tried.type === 'build_road' && FIFTH_ROADS.includes(tried.edge),
  },
  { id: 'largest_army', answer: [{ type: 'play_knight' }] },
  { id: 'end', answer: [] },
]

const same = (a: Move, b: Move): boolean => {
  if (a.type === 'offer_trade' && b.type === 'offer_trade')
    return sameResources(a.give, b.give) && sameResources(a.get, b.get)
  // The key order of a move is not ours to rely on.
  const entries = (value: Move) => JSON.stringify(Object.entries(value).sort())
  return entries(a) === entries(b)
}

export type Verdict = 'right' | 'other_place' | 'other_move'

/** What the lesson thinks of a legal move of the learner. */
export function judge(step: Step, tried: Move, view: SeatView): Verdict {
  if (!step.answer.some(({ type }) => type === tried.type)) return 'other_move'
  const isRight = step.accepts
    ? step.accepts(tried, view)
    : step.answer.some(answer => same(answer, tried))
  return isRight ? 'right' : 'other_place'
}
