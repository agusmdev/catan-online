import type {
  GameEvent,
  PublicView,
  ResourceCounts,
  Seat,
  SeatView,
  Trade,
  View,
} from '@/lib/engine/contract'
import type { LiveGame } from '@/lib/socket/hooks'
import type { LoggedMove } from '@/lib/socket/machine'
import type { GamePlayer, MoveOrigin } from '@/lib/socket/messages'
import examplesJson from './-paneles/examples.json'

/**
 * Trades and sevens as they happen, one frame for each update, for /dev/tratos. The views are the
 * contract's examples with the open trades changed, and the real rules engine says what is legal.
 */
const examples = examplesJson as unknown as {
  View: Record<string, SeatView>
  players: Record<'normal' | 'left', GamePlayer[]>
}

const NONE: ResourceCounts = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }
const cards = (some: Partial<ResourceCounts>): ResourceCounts => ({ ...NONE, ...some })

interface Frame {
  view: View
  events?: GameEvent[]
  origin?: MoveOrigin
  botAt?: Seat
  /** The clock of whoever must act, in ms: what is left when it arrives, and the whole. */
  clock?: { left: number; total: number }
}

const OTHER_HAND = cards({ wood: 3, brick: 1, wool: 1, wheat: 2, ore: 1 })
const ONE_ORE = cards({ ore: 1 })
const ONE_WOOD = cards({ wood: 1 })
const NO_TRADE: Trade = { offer: null, proposals: [] }

/** The same table from another seat. */
function from(
  base: string,
  seat: Seat | null,
  change: (game: PublicView) => void = () => {}
): View {
  const example = structuredClone(examples.View[base])
  const game = example.public
  change(game)
  if (seat === null) return { type: 'spectator', public: game }
  if (seat === example.seat) return example
  const held = Object.values(OTHER_HAND).reduce((sum, count) => sum + count, 0)
  if (seat === 1) game.players[1].resource_cards = held
  return {
    type: 'seat',
    seat,
    own: {
      resources: seat === 1 ? OTHER_HAND : cards({ wool: 2, wheat: 1 }),
      development: {
        knight: 0,
        victory_point: 0,
        road_building: 0,
        year_of_plenty: 0,
        monopoly: 0,
      },
      development_new: {
        knight: 0,
        victory_point: 0,
        road_building: 0,
        year_of_plenty: 0,
        monopoly: 0,
      },
      points: game.players[seat].public_points,
    },
    public: game,
  }
}

const trading = (seat: Seat | null, trade: Trade) =>
  from('main.owner', seat, game => {
    if (game.phase.type === 'main') game.phase.trade = trade
  })
const offer = (
  give: ResourceCounts,
  get: ResourceCounts,
  answers: [Seat, boolean][] = []
): Trade => ({
  offer: {
    type: 'offer',
    give,
    get,
    answers: answers.map(([seat, accepted]) => ({ seat, accepted })),
  } as Trade['offer'],
  proposals: [],
})
const made = (give: ResourceCounts, get: ResourceCounts): GameEvent[] => [
  { type: 'offer_made', seat: 0, give, get },
]
const BIG_GIVE = cards({ wool: 1, wheat: 2, ore: 3 })
const BIG_GET = cards({ wood: 2, brick: 1 })
const ports = (seat: Seat) => (game: PublicView) => {
  game.players[seat].rates = {
    wood: [3, 4],
    brick: [3, 4],
    wool: [3, 4],
    wheat: [2, 3, 4],
    ore: [3, 4],
  }
  if (game.phase.type === 'main') game.phase.trade = NO_TRADE
}
function oneOfEach(): View {
  const view = from('main.owner', 0, game => {
    game.players[0].rates = { wood: [4], brick: [4], wool: [4], wheat: [4], ore: [2, 4] }
    if (game.phase.type === 'main') game.phase.trade = NO_TRADE
  })
  if (view.type === 'seat') {
    view.own.resources = { wood: 1, brick: 1, wool: 1, wheat: 1, ore: 1 }
    view.public.players[0].resource_cards = 5
  }
  return view
}
const owing = (seat: Seat | null, seats: Seat[]) =>
  from('discard', seat, game => {
    if (game.phase.type !== 'discard') return
    game.phase.owed = game.phase.owed.filter(owed => seats.includes(owed.seat))
    game.must_act = seats
  })
const moving = (seat: Seat | null, cause: 'seven' | 'knight', poor = false) =>
  from('move_robber', seat, game => {
    if (game.phase.type !== 'move_robber') return
    game.phase.cause = cause
    if (poor) for (const rival of game.players.slice(1)) rival.resource_cards = 0
    if (cause === 'seven') game.phase.resume = { type: 'main', dice: [3, 4] }
  })
const SEVEN: GameEvent[] = [{ type: 'dice_rolled', seat: 0, dice: [3, 4] }]

export const CASES = {
  /** I am asked: the offer changes under my finger, then everything closes. */
  asked: [
    { view: trading(1, NO_TRADE), events: [{ type: 'turn_started', seat: 0, number: 9 }] },
    { view: trading(1, offer(ONE_ORE, ONE_WOOD)), events: made(ONE_ORE, ONE_WOOD) },
    { view: trading(1, offer(BIG_GIVE, BIG_GET)), events: made(BIG_GIVE, BIG_GET) },
    {
      view: trading(1, NO_TRADE),
      events: [{ type: 'road_built', seat: 0, edge: 3, source: 'purchase' }],
    },
  ],
  /** I cannot pay what is asked. */
  poor: [{ view: trading(2, offer(ONE_ORE, ONE_WOOD, [[1, true]])) }],
  accepted: [
    { view: trading(1, offer(ONE_ORE, ONE_WOOD, [[1, true]])), events: made(ONE_ORE, ONE_WOOD) },
    {
      view: trading(1, NO_TRADE),
      events: [{ type: 'trade_completed', seat: 0, partner: 1, give: ONE_ORE, get: ONE_WOOD }],
    },
  ],
  /** I accept: the bar goes back to what it was. */
  accepted_now: [
    { view: trading(1, offer(ONE_ORE, ONE_WOOD)), events: made(ONE_ORE, ONE_WOOD) },
    {
      view: trading(1, offer(ONE_ORE, ONE_WOOD, [[1, true]])),
      events: [{ type: 'offer_accepted', seat: 1 }],
    },
  ],
  looking: [
    {
      view: trading(1, {
        offer: { type: 'request', give: NONE, get: cards({ wood: 2 }) },
        proposals: [],
      }),
      events: made(NONE, cards({ wood: 2 })),
    },
    { view: trading(1, NO_TRADE), events: [{ type: 'offer_cancelled', seat: 0 }] },
  ],
  offering: [
    {
      view: trading(1, {
        offer: { type: 'request', give: cards({ ore: 2 }), get: NONE },
        proposals: [],
      }),
    },
  ],
  proposed: [
    {
      view: trading(1, {
        offer: null,
        proposals: [{ seat: 1, give: ONE_WOOD, get: ONE_ORE }],
      }),
      events: [{ type: 'proposal_made', seat: 1, give: ONE_WOOD, get: ONE_ORE }],
    },
  ],
  /** My offer, with every kind of answer arriving. */
  mine: [
    { view: trading(0, offer(ONE_ORE, ONE_WOOD)), events: made(ONE_ORE, ONE_WOOD) },
    {
      view: trading(0, offer(ONE_ORE, ONE_WOOD, [[1, true]])),
      events: [{ type: 'offer_accepted', seat: 1 }],
    },
    {
      view: trading(0, {
        ...offer(ONE_ORE, ONE_WOOD, [
          [1, true],
          [3, false],
        ]),
        proposals: [{ seat: 2, give: cards({ wheat: 1 }), get: cards({ ore: 2 }) }],
      }),
      events: [
        { type: 'proposal_made', seat: 2, give: cards({ wheat: 1 }), get: cards({ ore: 2 }) },
      ],
    },
    {
      view: trading(0, {
        ...offer(ONE_ORE, ONE_WOOD, [[3, false]]),
        proposals: [
          { seat: 1, give: ONE_WOOD, get: cards({ brick: 3 }) },
          { seat: 2, give: cards({ wheat: 1 }), get: cards({ ore: 3 }) },
        ],
      }),
      events: [{ type: 'proposal_made', seat: 1, give: ONE_WOOD, get: cards({ brick: 3 }) }],
    },
  ],
  /** My offer and a proposal; then I withdraw mine, and the proposal stays. */
  counter: [
    {
      view: trading(0, {
        ...offer(ONE_ORE, ONE_WOOD),
        proposals: [{ seat: 1, give: ONE_WOOD, get: cards({ ore: 2 }) }],
      }),
    },
    {
      view: trading(0, {
        offer: null,
        proposals: [{ seat: 1, give: ONE_WOOD, get: cards({ ore: 2 }) }],
      }),
      events: [{ type: 'offer_cancelled', seat: 0 }],
    },
  ],
  nothing: [{ view: trading(0, NO_TRADE) }],
  /** My clock begins to warn two seconds after the page opens. */
  hurry: [{ view: trading(0, NO_TRADE), clock: { left: 17_000, total: 60_000 } }],
  ports: [{ view: from('main.owner', 0, ports(0)) }],
  /** I buy a card, and then my time runs out. */
  own_news: [
    { view: trading(0, NO_TRADE), events: [{ type: 'turn_started', seat: 0, number: 9 }] },
    {
      view: trading(0, NO_TRADE),
      events: [{ type: 'development_bought_seen', seat: 0, card: 'monopoly' }],
    },
    {
      view: from('roll', 0, game => {
        if (game.phase.type === 'roll') game.phase.turn.active = 1
        game.must_act = [1]
      }),
      events: [{ type: 'turn_started', seat: 1, number: 10 }],
      origin: 'timer',
    },
  ],
  /** One card of each: nothing to give at 4:1, nor at 2:1 with a port of ore. */
  ore_port: [{ view: oneOfEach() }],
  watching: [
    { view: trading(null, offer(BIG_GIVE, BIG_GET, [[1, true]])), events: made(BIG_GIVE, BIG_GET) },
  ],
  discard: [
    { view: owing(0, [0, 1]), events: SEVEN },
    {
      view: owing(0, [1]),
      events: [{ type: 'cards_discarded', seat: 0, cards: cards({ wood: 1, wheat: 1, ore: 3 }) }],
      origin: 'timer',
    },
    { view: owing(0, [1]), botAt: 1 },
  ],
  waiting: [
    { view: owing(2, [0, 1]), events: SEVEN },
    {
      view: owing(2, [0]),
      events: [{ type: 'cards_discarded', seat: 1, cards: cards({ wood: 4 }) }],
    },
  ],
  /** The turn of another player ends, and mine begins. */
  my_turn: [
    {
      view: from('roll', 0, game => {
        if (game.phase.type === 'roll') game.phase.turn.active = 1
        game.must_act = [1]
      }),
    },
    { view: from('roll', 0), events: [{ type: 'turn_started', seat: 0, number: 9 }] },
  ],
  roll: [
    { view: from('roll', 0) },
    { view: trading(0, NO_TRADE), events: [{ type: 'dice_rolled', seat: 0, dice: [3, 5] }] },
  ],
  seven: [{ view: moving(0, 'seven'), events: SEVEN }],
  /** The same, and no rival has a card to steal. */
  knight_poor: [
    {
      view: moving(0, 'knight', true),
    },
  ],
  knight: [{ view: moving(0, 'knight') }],
  robbing: [
    {
      view: moving(1, 'knight'),
      events: [{ type: 'development_played', seat: 0, card: 'knight' }],
    },
    { view: moving(1, 'knight'), botAt: 0 },
    { view: from('steal', 1) },
    {
      view: trading(1, NO_TRADE),
      events: [{ type: 'theft_seen', thief: 0, victim: 1, resource: 'wheat' }],
    },
  ],
  steal: [
    { view: from('steal', 0) },
    {
      view: trading(0, NO_TRADE),
      events: [{ type: 'theft_seen', thief: 0, victim: 1, resource: 'ore' }],
    },
  ],
  steal_seen: [
    { view: from('steal', null) },
    { view: trading(null, NO_TRADE), events: [{ type: 'theft_hidden', thief: 0, victim: 1 }] },
  ],
} satisfies Record<string, Frame[]>
export type CaseId = keyof typeof CASES
export const CASE_IDS = Object.keys(CASES) as CaseId[]

const SERVER_TIME = 1798394400000

/** The game after some frames of a case, as the socket would have it. */
export function liveAt(id: CaseId, step: number, arrivedAt: number): LiveGame {
  const frames: Frame[] = CASES[id].slice(0, step + 1)
  const { view, botAt, clock } = frames[frames.length - 1]
  const count = view.public.players.length
  const players = examples.players.normal
    .slice(0, count)
    .map(player =>
      player.type === 'person' && player.seat === botAt
        ? { ...player, control: { type: 'bot' as const, reason: 'idle' as const } }
        : player
    )
  const log: LoggedMove[] = frames.map(({ events = [], origin = 'player' }, index) => ({
    seq: 10 + index,
    origin,
    events,
  }))
  return {
    connection: 'online',
    following: { status: 'live' },
    game: {
      game_id: '00000000-0000-4000-8000-000000000100',
      seq: 9 + frames.length,
      ranked: true,
      view,
      clocks: {
        server_time: SERVER_TIME,
        seats: view.public.must_act.map(seat => ({
          type: 'running',
          seat,
          deadline: SERVER_TIME + (clock?.left ?? 26_000 - seat * 3_000),
          total_ms: clock?.total ?? 30_000,
        })),
      },
      arrivedAt,
      players,
      log,
      outcome: null,
      delay_ms: 0,
    },
    pending: null,
    failure: null,
    reactions: [],
  }
}
