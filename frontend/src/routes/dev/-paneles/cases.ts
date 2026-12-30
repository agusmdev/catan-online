import {
  BOARD,
  type DevelopmentCounts,
  type GameEvent,
  type LegalMoves,
  type Move,
  type PublicView,
  type Resource,
  type ResourceCounts,
  type SeatView,
  type View,
} from '@/lib/engine/contract'
import type { Clocks, GamePlayer, Reaction, SeatClock, SeatMoveEvents } from '@/lib/socket/messages'
import examplesJson from './examples.json'
import hard from './hard-cases.json'

/**
 * Sample data for the test page. `examples.json` copies files of
 * contracts/examples: the browser build cannot see that folder, and
 * e2e/paneles.spec.ts fails when a copy is old. Nothing here is a rule: the
 * legal moves of a sample are written by hand to show a state of a panel.
 */
const examples = examplesJson as unknown as {
  View: Record<string, SeatView>
  LegalMoves: Record<string, LegalMoves>
  GameEvent: Record<string, GameEvent>
  players: Record<'normal' | 'grace' | 'left', GamePlayer[]>
}

export const PHASES = {
  first_player: 'first_player',
  setup_settlement: 'setup_settlement',
  setup_road: 'setup_road',
  roll: 'roll',
  discard: 'discard',
  move_robber: 'move_robber',
  steal: 'steal',
  main: 'main.owner',
  request: 'main_request',
  road_building: 'road_building',
  finished: 'finished.owner',
} as const
export type PhaseId = keyof typeof PHASES
export const PHASE_IDS = Object.keys(PHASES) as PhaseId[]

export const ROLES = ['active', 'other', 'spectator'] as const
export type Role = (typeof ROLES)[number]

export const EXTRAS = [
  'normal',
  'cards-25',
  'cards-1',
  'all-cards',
  'bought-now',
  'played-one',
  'short-supply',
  'empty-supply',
  'ports',
  'nothing-left',
  'full-table',
  'ending',
  'grace',
  'offline',
  'bot-plays',
  'stopped',
  'no-timer',
] as const
export type Extra = (typeof EXTRAS)[number]

export interface Sample {
  view: View
  legal: LegalMoves | null
  players: GamePlayer[]
  clocks: Clocks
  moves: SeatMoveEvents[]
  reactions: Partial<Record<number, Reaction>>
}

const NO_CARDS: DevelopmentCounts = {
  knight: 0,
  victory_point: 0,
  road_building: 0,
  year_of_plenty: 0,
  monopoly: 0,
}
const RESOURCES: Resource[] = ['wood', 'brick', 'wool', 'wheat', 'ore']
const none: ResourceCounts = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }
const sum = (counts: object) => Object.values(counts).reduce((all: number, n: number) => all + n, 0)

const cardMoves = (extra: Extra): Move[] => [
  { type: 'play_knight' },
  { type: 'play_road_building' },
  ...inventions(extra),
  ...RESOURCES.map((resource): Move => ({ type: 'play_monopoly', resource })),
]

function inventions(extra: Extra): Move[] {
  if (extra === 'empty-supply') return [{ type: 'play_year_of_plenty', cards: none }]
  if (extra === 'short-supply')
    return [{ type: 'play_year_of_plenty', cards: { ...none, wool: 1 } }]
  return examples.LegalMoves['roll.invention'].moves.filter(
    ({ type }) => type === 'play_year_of_plenty'
  )
}

function legalFor(view: SeatView, extra: Extra): LegalMoves {
  const { seat, own } = view
  const { phase, must_act: mustAct } = view.public
  const legal = (moves: Move[], limit: LegalMoves['limit'] = null): LegalMoves => ({
    seat,
    moves,
    limit,
    default: null,
  })
  const held = (['knight', 'road_building', 'year_of_plenty', 'monopoly'] as const).filter(
    card => own.development[card] > 0
  )
  const playable =
    extra === 'played-one'
      ? []
      : cardMoves(extra).filter(({ type }) => held.some(card => type === `play_${card}`))

  if (!mustAct.includes(seat)) {
    if (phase.type !== 'main') return legal([])
    const answers: Move[] =
      phase.trade.offer?.type === 'offer'
        ? [
            {
              type: 'accept_trade',
              turn: phase.turn.number,
              give: phase.trade.offer.give,
              get: phase.trade.offer.get,
            },
          ]
        : []
    return legal(answers, { type: 'propose_trade', cards: own.resources, max_each: 19 })
  }
  switch (phase.type) {
    case 'first_player':
      return legal([{ type: 'roll_first' }])
    case 'roll':
      return legal([{ type: 'roll_dice' }, ...playable])
    case 'main': {
      // Only so that no sample contradicts itself.
      const canPay = (item: 'road' | 'settlement' | 'city' | 'development') =>
        extra !== 'nothing-left' &&
        RESOURCES.every(resource => own.resources[resource] >= BOARD.costs[item][resource])
      const building = examples.LegalMoves['main.owner'].moves.filter(
        ({ type }) =>
          (type === 'build_road' && canPay('road')) ||
          (type === 'build_settlement' && canPay('settlement')) ||
          (type === 'build_city' && canPay('city')) ||
          (type === 'buy_development' && canPay('development'))
      )
      return legal([...building, ...playable, { type: 'end_turn' }])
    }
    default:
      return legal([])
  }
}

function changePublic(view: PublicView, extra: Extra, resourceCards: number): PublicView {
  const game = structuredClone(view)
  const [first, second, third] = game.players
  if (extra === 'cards-25' || extra === 'cards-1') first.resource_cards = resourceCards
  if (extra === 'nothing-left') {
    Object.assign(first, { roads_left: 0, settlements_left: 0, cities_left: 0 })
    game.deck_cards = 0
  }
  if (extra === 'all-cards') first.roads_left = 1
  if (extra === 'short-supply')
    game.supply = { wood: 'none', brick: 'none', wool: 'one', wheat: 'none', ore: 'none' }
  if (extra === 'empty-supply')
    game.supply = { wood: 'none', brick: 'none', wool: 'none', wheat: 'none', ore: 'none' }
  if (extra === 'ports')
    first.rates = { wood: [3, 4], brick: [3, 4], wool: [2, 3, 4], wheat: [3, 4], ore: [3, 4] }
  if (extra === 'full-table') {
    Object.assign(first, { resource_cards: 25, route_length: 15, public_points: 9 })
    Object.assign(second, { resource_cards: 19, development_cards: 12, public_points: 8 })
    Object.assign(third, { resource_cards: 14, route_length: 11 })
    second.played.knight = 14
  }
  if (extra === 'played-one' && 'turn' in game.phase) game.phase.turn.development_played = true
  return game
}

const ownResources: Partial<Record<Extra, ResourceCounts>> = {
  'cards-25': hard.bigHand,
  'full-table': hard.bigHand,
  'cards-1': hard.singleCard,
}
const ONE_OF_EACH: DevelopmentCounts = {
  knight: 2,
  victory_point: 1,
  road_building: 1,
  year_of_plenty: 1,
  monopoly: 1,
}
const oldCards: Partial<Record<Extra, DevelopmentCounts>> = {
  'all-cards': ONE_OF_EACH,
  'played-one': ONE_OF_EACH,
  'full-table': ONE_OF_EACH,
  'short-supply': ONE_OF_EACH,
  'empty-supply': ONE_OF_EACH,
  'bought-now': { ...NO_CARDS, knight: 1 },
}

function viewFor(phase: PhaseId, role: Role, extra: Extra): View {
  const example = examples.View[PHASES[phase]]
  const own = {
    ...example.own,
    resources: ownResources[extra] ?? example.own.resources,
    development: oldCards[extra] ?? example.own.development,
    development_new:
      extra === 'bought-now'
        ? { ...NO_CARDS, knight: 1, monopoly: 1 }
        : oldCards[extra]
          ? NO_CARDS
          : example.own.development_new,
  }
  const game = changePublic(example.public, extra, sum(own.resources))
  if (role === 'spectator') return { type: 'spectator', public: game }
  if (role === 'active') return { ...example, own, public: game }

  const seat =
    [...game.players].reverse().find(({ seat }) => !game.must_act.includes(seat))?.seat ?? 1
  return {
    type: 'seat',
    seat,
    own: {
      resources: hard.otherHand,
      development: { ...NO_CARDS, knight: 1 },
      development_new: NO_CARDS,
      points: game.players[seat].public_points,
    },
    public: game,
  }
}

const SERVER_TIME = 1798394400000

function clocksFor({ must_act: mustAct }: PublicView, extra: Extra): Clocks {
  if (extra === 'no-timer' || extra === 'bot-plays' || extra === 'stopped')
    return { server_time: SERVER_TIME, seats: [] }
  const total = 90_000
  return {
    server_time: SERVER_TIME,
    seats: mustAct.map(
      (seat): SeatClock =>
        extra === 'grace' || extra === 'offline'
          ? { type: 'paused', seat, remaining_ms: 38_000, total_ms: total }
          : {
              type: 'running',
              seat,
              deadline: SERVER_TIME + (extra === 'ending' ? 25_000 : 65_000 - seat * 7_000),
              total_ms: total,
            }
    ),
  }
}

function playersFor(extra: Extra, count: number): GamePlayer[] {
  const source =
    extra === 'grace' || extra === 'full-table'
      ? 'grace'
      : extra === 'bot-plays'
        ? 'left'
        : 'normal'
  const players = examples.players[source].slice(0, count)
  if (extra === 'offline')
    return players.map(player =>
      player.type === 'person' && player.seat === 0 ? { ...player, connected: false } : player
    )
  if (extra === 'bot-plays')
    return players.map(player =>
      player.type === 'person' && player.seat === 0
        ? { ...player, control: { type: 'bot', reason: 'idle' } }
        : player
    )
  if (extra !== 'full-table') return players
  return players.map(player =>
    player.type === 'person'
      ? {
          ...player,
          player: {
            ...player.player,
            display_name: hard.longNames[player.seat],
            is_guest: player.seat % 2 === 0,
          },
        }
      : player
  )
}

const AUDIENCE: Record<Role, (event: GameEvent) => boolean> = {
  active: ({ type }) => type !== 'theft_hidden' && type !== 'development_bought_hidden',
  other: ({ type }) => type !== 'theft_seen' && type !== 'development_bought_seen',
  spectator: ({ type }) => type !== 'theft_seen' && type !== 'development_bought_seen',
}

/** The examples are of a game of four; some samples have three players. */
const namesFourthSeat = (event: GameEvent) =>
  /"(seat|thief|victim|partner|receiver|previous|holder|winner)":3\b|"seats":\[[^\]]*3/.test(
    JSON.stringify(event)
  )

/** Every event of the contract examples, one move each, as this reader may see them. */
const allEvents = (role: Role, seats: number): SeatMoveEvents[] =>
  Object.values(examples.GameEvent)
    .filter(AUDIENCE[role])
    .filter(event => seats === 4 || !namesFourthSeat(event))
    .map((event, index) => ({
      seq: index + 1,
      origin:
        index === 4 || event.type === 'turn_started' ? 'timer' : index === 6 ? 'bot' : 'player',
      events: [event],
    }))

export function sampleFor(phase: PhaseId, role: Role, extra: Extra): Sample {
  const view = viewFor(phase, role, extra)
  const seats = view.public.players.length
  return {
    view,
    legal: view.type === 'seat' ? legalFor(view, extra) : null,
    players: playersFor(extra, seats),
    clocks: clocksFor(view.public, extra),
    moves: allEvents(role, seats),
    reactions:
      extra === 'full-table'
        ? { 1: { type: 'phrase', key: 'no_deal' }, 2: { type: 'emote', key: 'surprised' } }
        : {},
  }
}
