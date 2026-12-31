/** Each scenario in the middle of a game, for the developer page /dev/tablero3d and its specs. */
import { layoutOf, LARGE, SMALL, type Layout } from '@/features/board/geometry'
import { t } from '@/i18n/es'
import type {
  CaravanasOrder,
  CaravanasViewTable,
  Corner,
  Edge,
  HexContent,
  Port,
  Seat,
  SeatView,
} from '@/lib/engine/contract'
import { thingsOf } from './things'

const COLOURS = ['blue', 'red', 'orange', 'white', 'green', 'brown'] as const
type Way = readonly [Corner, Corner]
interface Own {
  settlements?: Corner[]
  cities?: Corner[]
  /** By their ends. */
  roads?: Way[]
}
const TERRAINS = ['mountains', 'pasture', 'forest', 'fields', 'hills'] as const
const NUMBERS = [5, 2, 6, 3, 8, 10, 9, 12, 11, 4] as const
const NONE = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }
const NO_CARDS = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }

const land = (count: number, deserts: readonly number[]) =>
  Array.from(
    { length: count },
    (_, hex): HexContent =>
      deserts.includes(hex)
        ? { type: 'desert' }
        : { type: 'land', terrain: TERRAINS[(hex * 3) % 5], number: NUMBERS[(hex * 7) % 10] }
  )
const RESOURCES = ['wood', 'brick', 'wool', 'wheat', 'ore'] as const
const portsAt = (edges: readonly Edge[]) =>
  edges.map((edge, index): Port => {
    const resource = RESOURCES.at(index)
    return resource ? { type: 'resource', edge, resource } : { type: 'any', edge }
  })
const ISLANDS = {
  small: {
    layout: SMALL,
    hexes: land(19, [9]),
    ports: portsAt([0, 3, 17, 18, 38, 49, 61, 66, 69]),
    robber: 11,
  },
  large: {
    layout: LARGE,
    hexes: land(30, [14, 20]),
    ports: portsAt([39, 18, 0, 4, 17, 50, 75, 102, 106, 99, 76]),
    robber: 22,
  },
}

const edgeBetween = ({ map }: Layout, [a, b]: Way): Edge => {
  const found = map.edges.findIndex(({ corners }) => corners.includes(a) && corners.includes(b))
  if (found < 0) throw new Error(`no edge from ${a} to ${b}`)
  return found
}

function scenario(
  size: keyof typeof ISLANDS,
  players: number,
  pieces: Own[],
  tableOf: (edge: (...way: Way) => Edge) => CaravanasViewTable,
  robber = ISLANDS[size].robber
): SeatView {
  const { layout, hexes, ports } = ISLANDS[size]
  const buildings: SeatView['public']['buildings'] = layout.map.corners.map(() => null)
  const roads: (Seat | null)[] = layout.map.edges.map(() => null)
  pieces.forEach(({ settlements = [], cities = [], roads: ways = [] }, seat) => {
    for (const corner of settlements) buildings[corner] = { seat, piece: 'settlement' }
    for (const corner of cities) buildings[corner] = { seat, piece: 'city' }
    for (const way of ways) roads[edgeBetween(layout, way)] = seat
  })
  const turn = { number: 30, first: 0, active: 0, development_played: false }
  const some = 'two_or_more' as const
  return {
    type: 'seat',
    seat: 0,
    own: { resources: NONE, development: NO_CARDS, development_new: NO_CARDS, points: 0 },
    public: {
      rules_version: 1,
      mode: 'variable',
      board: { hexes, ports },
      robber,
      buildings,
      roads,
      players: COLOURS.slice(0, players).map((colour, seat) => ({
        seat,
        colour,
        resource_cards: 0,
        development_cards: 0,
        played: { knight: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 },
        roads_left: 15,
        settlements_left: 5,
        cities_left: 4,
        route_length: 0,
        public_points: 2,
        rates: { wood: [4], brick: [4], wool: [4], wheat: [4], ore: [4] },
      })),
      supply: { wood: some, brick: some, wool: some, wheat: some, ore: some },
      deck_cards: 25,
      longest_road: null,
      largest_army: null,
      phase: { type: 'main', turn, dice: [4, 3], trade: { offer: null, proposals: [] } },
      must_act: [0],
      expansion: {
        type: 'caravanas',
        variants: { chronicles: false, gentle_robber: false, harbour_guild: false },
        chronicles: null,
        event: null,
        table: tableOf((...way) => edgeBetween(layout, way)),
      },
    },
  }
}

const zeros = (count: number) => Array.from({ length: count }, () => 0)
const wagon = (corner: Corner, carried: number) => {
  const load: CaravanasOrder[] = [
    { origin: 0, destination: 1 },
    { origin: 1, destination: 2 },
  ]
  return { corner, level: 3, strength: 10, load: load.slice(0, carried), hosts: [], joined: [] }
}
const byHex = <Value, Rest>(count: number, some: Record<number, Value>, rest: Rest) =>
  Array.from({ length: count }, (_, hex): Value | Rest => some[hex] ?? rest)

export const scenarios = {
  river_mills: scenario(
    'small',
    4,
    [
      {
        cities: [34],
        roads: [
          [28, 34],
          [34, 39],
        ],
      },
      {
        settlements: [30],
        roads: [
          [24, 30],
          [30, 36],
          [30, 35],
        ],
      },
      { settlements: [18], roads: [[18, 24]] },
      {
        cities: [41],
        settlements: [33],
        roads: [
          [41, 45],
          [41, 46],
          [28, 33],
        ],
      },
    ],
    () => ({ type: 'river_mills', mills: [18, 30, 33, 34, 41], keeper: 1 })
  ),
  fair: scenario(
    'small',
    4,
    [
      { settlements: [35], roads: [[35, 40]] },
      { settlements: [24], roads: [[24, 30]] },
      { settlements: [13], roads: [[13, 18]] },
      { cities: [29], roads: [[23, 29]] },
    ],
    () => ({
      type: 'fair',
      coins: zeros(4),
      charters: zeros(4),
      prices: { wood: 3, brick: 3, wool: 3, wheat: 3, ore: 3 },
      hex: 8,
      deals: 0,
    })
  ),
  lanterns: scenario(
    'small',
    4,
    [
      {
        settlements: [35],
        roads: [
          [30, 35],
          [35, 40],
        ],
      },
      {
        settlements: [31],
        roads: [
          [24, 30],
          [19, 24],
        ],
      },
      { cities: [18], roads: [[18, 24]] },
      { settlements: [28], roads: [[28, 34]] },
    ],
    () => ({ type: 'lanterns', caravan: 35, lanterns: zeros(4), guide: null })
  ),
  coast_fires: scenario(
    'small',
    4,
    [
      {
        settlements: [44],
        roads: [
          [40, 44],
          [35, 40],
        ],
      },
      { settlements: [40], roads: [[40, 45]] },
      {
        cities: [16],
        roads: [
          [16, 22],
          [11, 16],
        ],
      },
      { cities: [41], roads: [[36, 41]] },
    ],
    edge => ({
      type: 'coast_fires',
      raiders: byHex(19, { 12: 2, 16: 2, 18: 1, 17: 2, 7: 2, 11: 1, 1: 1 }, 0),
      beacons: byHex(19, { 2: 0, 15: 1, 3: 2, 6: 3 }, null),
      riders: [
        { edge: edge(16, 22), seat: 2, rode: false },
        { edge: edge(22, 28), seat: 3, rode: false },
        { edge: edge(35, 40), seat: 0, rode: false },
        { edge: edge(40, 44), seat: 0, rode: false },
        { edge: edge(40, 45), seat: 1, rode: false },
      ].sort((a, b) => a.edge - b.edge),
    }),
    16
  ),
  workshops: scenario(
    'small',
    4,
    [
      {
        settlements: [31],
        roads: [
          [30, 35],
          [29, 35],
          [34, 39],
        ],
      },
      {
        settlements: [44],
        roads: [
          [19, 24],
          [24, 30],
          [30, 36],
          [36, 41],
        ],
      },
      { cities: [30], roads: [[18, 24]] },
      {
        settlements: [28],
        roads: [
          [29, 34],
          [28, 34],
        ],
      },
    ],
    edge => ({
      type: 'workshops',
      coins: zeros(4),
      wagons: [wagon(30, 2), wagon(36, 1), wagon(30, 1), wagon(36, 0)],
      open: [],
      closed: 0,
      paved: [edge(24, 30), edge(30, 35), edge(29, 34), edge(18, 24)].sort((a, b) => a - b),
    })
  ),
  duel: scenario(
    'small',
    2,
    [
      {
        settlements: [35],
        cities: [41],
        roads: [
          [30, 35],
          [40, 45],
          [36, 41],
        ],
      },
      {
        settlements: [19],
        cities: [28],
        roads: [
          [19, 25],
          [28, 34],
        ],
      },
      {
        settlements: [24, 29],
        roads: [
          [24, 30],
          [18, 24],
          [29, 34],
        ],
      },
    ],
    () => ({ type: 'duel', favours: [0, 0] })
  ),
  river_mills_large: scenario(
    'large',
    6,
    [
      {
        settlements: [36],
        roads: [
          [36, 43],
          [29, 36],
        ],
      },
      {
        cities: [50],
        roads: [
          [43, 50],
          [50, 56],
        ],
      },
      {
        settlements: [62],
        roads: [
          [56, 62],
          [62, 67],
        ],
      },
      {
        settlements: [28],
        roads: [
          [28, 35],
          [28, 34],
        ],
      },
      {
        cities: [37],
        roads: [
          [37, 44],
          [31, 37],
        ],
      },
      {
        settlements: [71],
        roads: [
          [71, 75],
          [67, 71],
        ],
      },
    ],
    () => ({ type: 'river_mills', mills: [28, 36, 37, 50, 62, 71], keeper: 1 })
  ),
  workshops_large: scenario(
    'large',
    6,
    [
      {
        settlements: [43],
        roads: [
          [43, 50],
          [50, 56],
        ],
      },
      { cities: [56], roads: [[56, 62]] },
      {
        settlements: [28],
        roads: [
          [28, 34],
          [34, 41],
        ],
      },
      { settlements: [31], roads: [[31, 38]] },
      {
        cities: [37],
        roads: [
          [37, 44],
          [38, 45],
        ],
      },
      {
        settlements: [67],
        roads: [
          [67, 71],
          [62, 67],
        ],
      },
    ],
    edge => ({
      type: 'workshops',
      coins: zeros(6),
      wagons: [wagon(62, 2), wagon(62, 1), wagon(62, 0), wagon(56, 1), wagon(56, 2), wagon(56, 0)],
      open: [],
      closed: 0,
      paved: [edge(28, 34), edge(56, 62), edge(62, 67)].sort((a, b) => a - b),
    })
  ),
} satisfies Record<string, SeatView>

const { scenarios: texts } = t.caravanas
const named = (name: keyof typeof texts, players: number) => `${texts[name].name}: ${players}`
export const scenarioNames: Record<keyof typeof scenarios, string> = {
  river_mills: named('river_mills', 4),
  fair: named('fair', 4),
  lanterns: named('lanterns', 4),
  coast_fires: named('coast_fires', 4),
  workshops: named('workshops', 4),
  duel: named('duel', 2),
  river_mills_large: named('river_mills', 6),
  workshops_large: named('workshops', 6),
}

/** The same land and the same pieces of the base game, with nothing of the expansion. */
export function withoutThings(view: SeatView): SeatView {
  const { expansion, ...base } = view.public
  if (!expansion) return view
  const { edges } = layoutOf(base.board).map
  // A road over the river is a bridge.
  const { river } = thingsOf(view.public)
  const isOfPlayer = (seat: Seat | undefined) => seat !== undefined && seat < base.players.length
  return {
    ...view,
    public: {
      ...base,
      buildings: base.buildings.map(building => (isOfPlayer(building?.seat) ? building : null)),
      roads: edges.map((_, edge) => {
        const seat = base.roads[edge]
        return seat !== null && isOfPlayer(seat) && !river.includes(edge) ? seat : null
      }),
    },
  }
}
