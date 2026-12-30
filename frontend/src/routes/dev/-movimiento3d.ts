import { positions } from '@/features/board/dev/positions'
import {
  BOARD,
  RESOURCE_VALUES,
  type Building,
  type Corner,
  type Dice,
  type Edge,
  type Gain,
  type GameEvent,
  type Hex,
  type PublicView,
  type Resource,
  type ResourceCounts,
  type ResourceTerrain,
  type Seat,
  type SeatView,
  type View,
} from '@/lib/engine/contract'
import type { LiveGame } from '@/lib/socket/hooks'
import type { MoveOrigin } from '@/lib/socket/messages'
import { sampleFor } from './-paneles/cases'

/** Things that happen in a game, one for each button of /dev/movimiento3d. */

export const ME: Seat = 0
const RIVAL: Seat = 2
const OTHER: Seat = 1

const cards = (some: Partial<ResourceCounts>): ResourceCounts => ({
  wood: 0,
  brick: 0,
  wool: 0,
  wheat: 0,
  ore: 0,
  ...some,
})

/** A game for four, close to its end, with the panels of the example game around it. */
export function startLive(at: number): LiveGame {
  const { view, players, clocks, moves } = sampleFor('main', 'active', 'full-table')
  const { board, buildings, roads, robber } = positions.late.public
  return {
    connection: 'online',
    following: { status: 'live' },
    pending: null,
    failure: null,
    reactions: [],
    game: {
      game_id: '00000000-0000-4000-8000-000000000213',
      seq: moves.length,
      ranked: false,
      view: {
        ...(view as SeatView),
        public: { ...view.public, board, buildings, roads, robber },
      },
      clocks,
      arrivedAt: at,
      players,
      log: moves,
      outcome: null,
      delay_ms: 0,
    },
  }
}

/**
 * What a roll gives me is in my hand too: the engine refuses a view whose hand has another number of
 * cards than its seat says, and the screen would then show that it has no rules.
 */
export function withHand(view: View, events: readonly GameEvent[]): View {
  if (view.type !== 'seat') return view
  const resources = { ...view.own.resources }
  for (const event of events) {
    if (event.type !== 'resources_produced') continue
    for (const { seat, cards: got } of event.gains) {
      if (seat !== view.seat) continue
      for (const resource of RESOURCE_VALUES) resources[resource] += got[resource]
    }
  }
  return { ...view, own: { ...view.own, resources } }
}

export interface Happening {
  events: GameEvent[]
  origin?: MoveOrigin
  /** What the move changes on the board. */
  change?: Partial<PublicView>
}

const numberOf = ({ board }: PublicView, hex: Hex) => {
  const content = board.hexes[hex]
  return content.type === 'desert' ? null : content.number
}
const diceFor = (sum: number): Dice => {
  const first = Math.max(1, Math.min(6, Math.floor(sum / 2)))
  return [first, sum - first] as Dice
}

/** The dice that the screen shows from now on. */
const withDice = ({ phase }: PublicView, dice: Dice): Partial<PublicView> =>
  'dice' in phase ? { phase: { ...phase, dice } } : {}

function rolled(view: PublicView, seat: Seat, sum: number): Happening {
  const hexes = BOARD.hexes.flatMap(({ hex }) =>
    numberOf(view, hex) === sum && view.robber !== hex ? hex : []
  )
  const gains = view.players.flatMap(({ seat: who }): Gain[] => {
    const got = cards({})
    for (const hex of hexes) {
      const content = view.board.hexes[hex]
      if (content.type === 'desert') continue
      for (const corner of BOARD.hexes[hex].corners) {
        const building = view.buildings[corner]
        if (building?.seat !== who) continue
        got[BOARD.terrain_resources[content.terrain]] += building.piece === 'city' ? 2 : 1
      }
    }
    return Object.values(got).some(count => count > 0) ? [{ seat: who, cards: got }] : []
  })
  const dice = diceFor(sum)
  const players = view.players.map((player, who) => {
    const got = gains.find(gain => gain.seat === who)?.cards ?? cards({})
    const count = Object.values(got).reduce((all, one) => all + one, 0)
    return { ...player, resource_cards: player.resource_cards + count }
  })
  return {
    change: { ...withDice(view, dice), players },
    events: [
      { type: 'dice_rolled', seat, dice },
      { type: 'resources_produced', hexes, gains, shortages: [] },
    ],
  }
}

/** The number that gives the most on this land. */
function numberFor(view: PublicView, terrain: ResourceTerrain): number {
  const worth = (hex: Hex) =>
    BOARD.hexes[hex].corners.filter(corner => view.buildings[corner]).length
  const [best] = BOARD.hexes
    .filter(({ hex }) => {
      const content = view.board.hexes[hex]
      return content.type !== 'desert' && content.terrain === terrain && hex !== view.robber
    })
    .sort((a, b) => worth(b.hex) - worth(a.hex))
  return numberOf(view, best.hex) ?? 6
}

const ways = (view: PublicView, seat: Seat): Corner[] =>
  view.roads.flatMap((owner, edge) => (owner === seat ? BOARD.edges[edge].corners : []))

const freeEdge = (view: PublicView, seat: Seat): Edge =>
  BOARD.edges.find(
    ({ edge, corners }) =>
      view.roads[edge] === null && corners.some(corner => ways(view, seat).includes(corner))
  )?.edge ?? 0

const freeCorner = (view: PublicView): Corner =>
  BOARD.corners.find(
    ({ corner, neighbours, hexes }) =>
      hexes.length > 1 &&
      !view.buildings[corner] &&
      neighbours.every(other => !view.buildings[other])
  )?.corner ??
  BOARD.corners.find(({ corner }) => !view.buildings[corner])?.corner ??
  0

const withRoad = (view: PublicView, edge: Edge, seat: Seat) =>
  view.roads.map((owner, other) => (other === edge ? seat : owner))
const withBuilding = (view: PublicView, corner: Corner, building: Building) =>
  view.buildings.map((old, other) => (other === corner ? building : old))

function road(view: PublicView, seat: Seat): Happening {
  const edge = freeEdge(view, seat)
  return {
    events: [{ type: 'road_built', seat, edge, source: 'purchase' }],
    change: { roads: withRoad(view, edge, seat) },
  }
}
function settlement(view: PublicView, seat: Seat, isSetup = false): Happening {
  const corner = freeCorner(view)
  const got = cards({})
  for (const hex of BOARD.corners[corner].hexes) {
    const content = view.board.hexes[hex]
    if (content.type !== 'desert') got[BOARD.terrain_resources[content.terrain]]++
  }
  return {
    events: [
      { type: 'settlement_built', seat, corner, source: isSetup ? 'setup' : 'purchase' },
      ...(isSetup ? [{ type: 'starting_resources' as const, seat, cards: got }] : []),
    ],
    change: { buildings: withBuilding(view, corner, { seat, piece: 'settlement' }) },
  }
}
function city(view: PublicView, seat: Seat): Happening {
  const corner = view.buildings.findIndex(
    building => building?.seat === seat && building.piece === 'settlement'
  )
  if (corner < 0) return { events: [] }
  return {
    events: [{ type: 'city_built', seat, corner }],
    change: { buildings: withBuilding(view, corner, { seat, piece: 'city' }) },
  }
}

/** Far away, then near, then far again. */
function robber(view: PublicView, thief: Seat, victim: Seat, seen: Resource | null): Happening {
  const hex = view.robber === 7 ? 11 : view.robber === 11 ? 5 : 7
  return {
    events: [
      { type: 'robber_moved', seat: thief, origin: view.robber, hex },
      seen
        ? { type: 'theft_seen', thief, victim, resource: seen }
        : { type: 'theft_hidden', thief, victim },
    ],
    change: { robber: hex },
  }
}

const mine = (happening: Happening): Happening => ({ ...happening, origin: 'player' })

export const HAPPENINGS = {
  dados: view => ({
    events: [
      { type: 'dice_rolled', seat: RIVAL, dice: [1, 1] },
      { type: 'resources_produced', hexes: [], gains: [], shortages: [] },
    ],
    change: withDice(view, [1, 1]),
  }),
  cosecha: view => rolled(view, OTHER, 9),
  siete: view => ({
    events: [{ type: 'dice_rolled', seat: ME, dice: [3, 4] }],
    change: withDice(view, [3, 4]),
  }),
  forest: view => rolled(view, ME, numberFor(view, 'forest')),
  hills: view => rolled(view, ME, numberFor(view, 'hills')),
  pasture: view => rolled(view, ME, numberFor(view, 'pasture')),
  fields: view => rolled(view, ME, numberFor(view, 'fields')),
  mountains: view => rolled(view, ME, numberFor(view, 'mountains')),
  road: view => road(view, RIVAL),
  myRoad: view => mine(road(view, ME)),
  settlement: view => settlement(view, OTHER),
  mySettlement: view => mine(settlement(view, ME)),
  city: view => city(view, RIVAL),
  myCity: view => mine(city(view, ME)),
  inicio: view => settlement(view, OTHER, true),
  ladron: view => robber(view, OTHER, RIVAL, null),
  miLadron: view => mine(robber(view, ME, RIVAL, 'ore')),
  descarte: () => ({
    events: [{ type: 'cards_discarded', seat: OTHER, cards: cards({ wood: 2, wool: 1, ore: 2 }) }],
  }),
  trato: () => ({
    events: [
      {
        type: 'trade_completed',
        seat: ME,
        partner: RIVAL,
        give: cards({ wool: 2 }),
        get: cards({ ore: 1 }),
      },
    ],
  }),
  banco: () => ({
    events: [{ type: 'supply_traded', seat: ME, give: 'wood', rate: 3, get: 'brick' }],
  }),
  compra: () => ({ events: [{ type: 'development_bought_hidden', seat: OTHER }] }),
  monopoly: () => ({
    events: [
      { type: 'development_played', seat: OTHER, card: 'monopoly' },
      {
        type: 'monopoly_taken',
        seat: OTHER,
        resource: 'wheat',
        losses: [
          { seat: 0, count: 2 },
          { seat: 2, count: 3 },
          { seat: 3, count: 1 },
        ],
      },
    ],
  }),
  plenty: () => ({
    events: [
      { type: 'development_played', seat: RIVAL, card: 'year_of_plenty' },
      { type: 'year_of_plenty_taken', seat: RIVAL, cards: cards({ ore: 1, wheat: 1 }) },
    ],
  }),
  knight: () => ({ events: [{ type: 'development_played', seat: ME, card: 'knight' }] }),
  ruta: () => ({
    events: [{ type: 'award_changed', award: 'longest_road', previous: null, holder: ME }],
  }),
  ejercito: () => ({
    events: [{ type: 'award_changed', award: 'largest_army', previous: OTHER, holder: RIVAL }],
  }),
  victoria: () => ({ events: [{ type: 'game_finished', winner: ME, results: [] }] }),
} satisfies Record<string, (view: PublicView) => Happening>

export type HappeningName = keyof typeof HAPPENINGS
export const happeningNames = Object.keys(HAPPENINGS) as [HappeningName, ...HappeningName[]]
