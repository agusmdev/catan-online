import type { LiveGame } from '@/lib/socket/hooks'
import type { Clocks, GamePlayer, SeatMoveEvents } from '@/lib/socket/messages'
import {
  MURALLAS_FACE_VALUES,
  type GameEvent,
  type MurallasActionCard,
  type MurallasEvent,
  type MurallasView,
  type PublicView,
  type ResourceCounts,
  type SeatView,
  type View,
} from '@/lib/engine/contract'
import { branchOf, murallasOf } from '@/features/expansions/murallas/facts'
import { mapResources, totalOf } from '@/features/game/hand/resources'
import { SMALL } from '@/features/board/geometry'
import samples from '../-paneles/examples.json'
import json from './examples.json'

/**
 * Moments of a game of Murallas. `examples.json` copies files of contracts/examples, because the
 * browser build cannot see that folder; e2e/murallas.spec.ts fails when a copy is old. The other
 * moments change one of them by hand to show a state of the screen.
 */
export const examples = json as unknown as {
  View: Record<'main.owner' | 'sack.owner' | 'retreat.owner' | 'chase.owner', SeatView> &
    Record<'main.spectator', View>
  GameEvent: Record<string, GameEvent>
}

export const MOMENTS = [
  'contrato',
  'turno',
  'ruina',
  'primera',
  'saqueo',
  'retirada',
  'ahuyentar',
  'descartar',
  'espera',
  'mirar',
] as const
export type Moment = (typeof MOMENTS)[number]

const ME = 0
const NO_ACTIONS = examples.View['main.owner'].own.expansion?.actions

/** A changed copy, in which the numbers that everybody sees fit the hand of the reader. */
function changed(
  source: SeatView,
  change: (view: SeatView, all: MurallasView, table: PublicView) => void
): SeatView {
  const view = structuredClone(source)
  const all = murallasOf(view.public)
  if (all) change(view, all, view.public)
  view.public.players[ME].resource_cards = totalOf(view.own.resources)
  return view
}

const RICH: ResourceCounts = mapResources(
  kind => ({ wood: 3, brick: 2, wool: 3, wheat: 2, ore: 3, tile: 4, ale: 2, steel: 2 })[kind]
)

function holdActions(view: SeatView, all: MurallasView, cards: MurallasActionCard[]) {
  if (view.own.expansion?.type !== 'murallas' || !NO_ACTIONS) return
  const actions = Object.fromEntries(Object.keys(NO_ACTIONS).map(card => [card, 0]))
  all.held[ME] = { works: 0, fair: 0, watch: 0 }
  for (const card of cards) {
    actions[card]++
    all.held[ME][branchOf(card)]++
  }
  view.own.expansion.actions = actions as unknown as typeof NO_ACTIONS
}

/** Everything can be done: cards, roads to march on, and a banner of each kind. */
const rich = (cards: MurallasActionCard[]) =>
  changed(examples.View['main.owner'], (view, all, table) => {
    view.own.resources = RICH
    for (const edge of [50, 51, 57]) table.roads[edge] = ME
    table.players[ME].route_length = 5
    all.banners = [
      ...all.banners.filter(({ seat }) => seat !== ME),
      { corner: 35, seat: ME, rank: 1, ready: false, today: 'idle' },
      { corner: 39, seat: ME, rank: 2, ready: true, today: 'idle' },
    ]
    all.raid.shares = [3, 0, 4]
    all.turn = { ...all.turn, actions_played: 0, road_crew: false }
    holdActions(view, all, cards)
  })

function viewOf(moment: Moment, cards: MurallasActionCard[]): View {
  switch (moment) {
    case 'contrato':
      return examples.View['main.owner']
    case 'turno':
      return rich(cards)
    case 'ruina':
      // A city in ruins with the landmark in it, and the raid at the door.
      return changed(rich(cards), (_view, all) => {
        all.walls = all.walls.filter(corner => corner !== 44)
        all.ruins = [...all.ruins, 44].sort((a, b) => a - b)
        all.raid = { ...all.raid, day: 5, attacks: 2, strength: 6, shares: [2, 0, 3] }
        all.turn.market_day = true
      })
    case 'primera':
      return changed(examples.View['main.owner'], (view, all, table) => {
        table.phase = { type: 'setup_settlement', first: ME, round: 1, active: ME }
        table.buildings = table.buildings.map(() => null)
        table.roads = table.roads.map(() => null)
        view.own.resources = mapResources(() => 0)
        view.own.points = 0
        holdActions(view, all, [])
        table.players.forEach((player, seat) => {
          Object.assign(player, { public_points: 0, resource_cards: 0, route_length: 0 })
          Object.assign(player, { roads_left: 15, settlements_left: 5, cities_left: 4 })
          all.held[seat] = { works: 0, fair: 0, watch: 0 }
        })
        Object.assign(all, {
          levels: all.levels.map(() => ({ works: 0, fair: 0, watch: 0 })),
          landmarks: { works: null, fair: null, watch: null },
          walls: [],
          ruins: [],
          banners: [],
          laurels: all.laurels.map(() => 0),
          safe: [],
          raid: { day: 0, attacks: 0, strength: 0, shares: all.raid.shares.map(() => 0) },
        })
      })
    case 'saqueo':
      return examples.View['sack.owner']
    case 'retirada':
      // The example is about a rival. Here it is the banner of the reader.
      return changed(rich(cards), (_view, all, table) => {
        const turn = { number: 8, first: 1, active: 1, development_played: false }
        const phase = { type: 'retreat', dice: [4, 6], seat: ME, rank: 1, origin: 39 } as const
        table.phase = {
          type: 'expansion',
          turn,
          phase: { type: 'murallas', phase: { ...phase, dice: [4, 6] } },
        }
        table.must_act = [ME]
        all.banners = all.banners.map(banner =>
          banner.corner === 39 ? { ...banner, seat: 1, ready: false, today: 'acted' } : banner
        )
      })
    case 'ahuyentar':
      return examples.View['chase.owner']
    case 'descartar':
      return changed(rich(cards), (view, _all, table) => {
        const count = Math.floor(totalOf(view.own.resources) / 2)
        const turn = { number: 7, first: 1, active: 1, development_played: false }
        table.phase = { type: 'discard', turn, dice: [3, 4], owed: [{ seat: ME, count }] }
        table.must_act = [ME]
      })
    case 'espera':
      return changed(rich(cards), (_view, _all, table) => {
        const turn = { number: 8, first: 1, active: 1, development_played: false }
        table.phase = {
          type: 'main',
          turn,
          dice: [2, 4],
          trade: { offer: null, proposals: [] },
        }
        table.must_act = [1]
      })
    case 'mirar':
      return examples.View['main.spectator']
  }
}

/** As this reader may see them: a card that somebody else drew stays hidden. */
const isFor = (event: GameEvent, me: number | null) => {
  if (event.type === 'expansion_secret') return event.event.event.seat === me
  return true
}

const murallasEvent = (event: MurallasEvent): GameEvent => ({
  type: 'expansion',
  event: { type: 'murallas', event },
})

/** The rolls that the button of the page plays, one for each side of the die. */
export const ROLLS: MurallasEvent[][] = MURALLAS_FACE_VALUES.map((face, index) => {
  const rolled: MurallasEvent = { type: 'event_rolled', seat: ME, face }
  switch (face) {
    case 'march':
      return [rolled, { type: 'raid_moved', origin: 4, day: 5 }]
    case 'forced_march':
      return [
        rolled,
        { type: 'raid_moved', origin: 4, day: 6 },
        { type: 'raid_attacked', strength: 6, shares: [3, 0, 4], held: true },
        { type: 'laurel_won', seat: 2 },
      ]
    case 'muster':
      return [rolled, { type: 'banner_mustered', seat: 1, corner: 4 }]
    default:
      return [rolled, { type: 'action_drawn_hidden', seat: 1 + (index % 2), branch: face }]
  }
})

export function rollStep(index: number, view: PublicView): GameEvent[] {
  const events = ROLLS[index % ROLLS.length]
  return [
    { type: 'dice_rolled', seat: ME, dice: [2, 3] },
    ...events.map(murallasEvent),
    {
      type: 'resources_produced',
      hexes: SMALL.map.hexes
        .map(({ hex }) => hex)
        .filter(hex => {
          const content = view.board.hexes[hex]
          return 'number' in content && content.number === 5
        }),
      gains: [],
      shortages: [],
    },
  ]
}

function logOf(view: View): SeatMoveEvents[] {
  const me = view.type === 'seat' ? view.seat : null
  const turn: GameEvent = { type: 'turn_started', seat: ME, number: 7 }
  const past = Object.values(examples.GameEvent).filter(event => isFor(event, me))
  return [
    ...past.map(event => [event]),
    [turn],
    [
      { type: 'dice_rolled', seat: ME, dice: [4, 6] } as const,
      murallasEvent({ type: 'event_rolled', seat: ME, face: 'march' }),
      murallasEvent({ type: 'raid_moved', origin: 3, day: 4 }),
    ],
  ].map((events, index) => ({
    seq: index + 1,
    origin: 'player',
    events: events as SeatMoveEvents['events'],
  }))
}

const SERVER_TIME = 1798394400000

export function liveOf(moment: Moment, cards: MurallasActionCard[], arrivedAt: number): LiveGame {
  const view = viewOf(moment, cards)
  const clocks: Clocks = {
    server_time: SERVER_TIME,
    seats: view.public.must_act.map(seat => ({
      type: 'running',
      seat,
      deadline: SERVER_TIME + 600_000,
      total_ms: 600_000,
    })),
  }
  const log = moment === 'primera' ? [] : logOf(view)
  const players = samples.players.normal as unknown as GamePlayer[]
  return {
    connection: 'online',
    following: { status: 'live' },
    pending: null,
    failure: null,
    reactions: [],
    game: {
      game_id: '00000000-0000-4000-8000-000000000300',
      seq: log.length,
      ranked: false,
      view,
      clocks,
      arrivedAt,
      players: players.slice(0, view.public.players.length),
      log,
      outcome: null,
      delay_ms: view.type === 'spectator' ? 120_000 : 0,
    },
  }
}
