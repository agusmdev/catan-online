import {
  BOARD,
  type Board,
  type Building,
  type Corner,
  type Edge,
  type Hex,
  type HexContent,
  type LandHex,
  type Port,
  type SeatView,
} from '@/lib/engine/contract'
import { fullest } from '@/features/expansions/voyages/dev/fullest'
import voyagesLarge from '@/features/expansions/voyages/dev/large.json'
import voyagesSmall from '@/features/expansions/voyages/dev/small.json'
import crowded from './crowded.json'

/** Positions for the developer page: whole views, as the engine would send them to seat 0. */

type Land = [LandHex['terrain'], LandHex['number']] | 'desert'
interface Pieces {
  settlements: Corner[]
  cities: Corner[]
  roads: Edge[]
}

const hexes = (contents: Land[]): HexContent[] =>
  contents.map(content =>
    content === 'desert'
      ? { type: 'desert' }
      : { type: 'land', terrain: content[0], number: content[1] }
  )
const any = (edge: Edge): Port => ({ type: 'any', edge })
const port = (edge: Edge, resource: Extract<Port, { type: 'resource' }>['resource']): Port => ({
  type: 'resource',
  edge,
  resource,
})
const nothing = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }
const noCards = {
  knight: 0,
  victory_point: 0,
  road_building: 0,
  year_of_plenty: 0,
  monopoly: 0,
}

function position(
  mode: 'fixed' | 'variable',
  board: Board,
  robber: Hex,
  pieces: Pieces[],
  phase: SeatView['public']['phase']
): SeatView {
  const buildings: (Building | null)[] = BOARD.corners.map(() => null)
  const roads: (number | null)[] = BOARD.edges.map(() => null)
  pieces.forEach((own, seat) => {
    for (const corner of own.settlements) buildings[corner] = { seat, piece: 'settlement' }
    for (const corner of own.cities) buildings[corner] = { seat, piece: 'city' }
    for (const edge of own.roads) roads[edge] = seat
  })
  return {
    type: 'seat',
    seat: 0,
    own: { resources: nothing, development: noCards, development_new: noCards, points: 0 },
    public: {
      rules_version: 1,
      mode,
      board,
      robber,
      buildings,
      roads,
      players: pieces.map((own, seat) => ({
        seat,
        colour: (['blue', 'red', 'orange', 'white'] as const)[seat],
        resource_cards: 0,
        development_cards: 0,
        played: { knight: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 },
        roads_left: BOARD.pieces.road - own.roads.length,
        settlements_left: BOARD.pieces.settlement - own.settlements.length,
        cities_left: BOARD.pieces.city - own.cities.length,
        route_length: 0,
        public_points: own.settlements.length + 2 * own.cities.length,
        rates: { wood: [4], brick: [4], wool: [4], wheat: [4], ore: [4] },
      })),
      supply: {
        wood: 'two_or_more',
        brick: 'two_or_more',
        wool: 'two_or_more',
        wheat: 'two_or_more',
        ore: 'two_or_more',
      },
      deck_cards: 25,
      longest_road: null,
      largest_army: null,
      phase,
      must_act: [0],
    },
  }
}

/** contracts/rules.md section 4. */
const fixedBoard: Board = {
  hexes: hexes([
    'desert',
    ['fields', 8],
    ['pasture', 11],
    ['hills', 6],
    ['pasture', 3],
    ['forest', 4],
    ['mountains', 9],
    ['forest', 10],
    ['fields', 5],
    ['hills', 12],
    ['forest', 11],
    ['pasture', 5],
    ['fields', 2],
    ['hills', 9],
    ['mountains', 4],
    ['forest', 8],
    ['mountains', 6],
    ['fields', 3],
    ['pasture', 10],
  ]),
  ports: [
    any(0),
    port(3, 'wool'),
    any(17),
    port(18, 'ore'),
    any(38),
    port(49, 'wheat'),
    port(61, 'brick'),
    any(66),
    port(69, 'wood'),
  ],
}

/** One result of the random setup, contracts/rules.md section 5. */
const variableBoard: Board = {
  hexes: hexes([
    ['pasture', 8],
    ['fields', 4],
    ['pasture', 11],
    ['forest', 10],
    'desert',
    ['forest', 3],
    ['hills', 12],
    ['forest', 5],
    ['hills', 9],
    ['pasture', 11],
    ['mountains', 6],
    ['mountains', 9],
    ['hills', 2],
    ['mountains', 4],
    ['pasture', 5],
    ['forest', 10],
    ['fields', 6],
    ['fields', 3],
    ['fields', 8],
  ]),
  ports: [
    any(0),
    port(3, 'wheat'),
    any(5),
    port(18, 'wood'),
    port(22, 'brick'),
    any(38),
    any(54),
    port(61, 'wool'),
    port(69, 'ore'),
  ],
}

const turn = (number: number) => ({ number, first: 0, active: 0, development_played: false })

/** Turn 89 of a real game: the board that was hard to read. */
const full = crowded as SeatView

export const positions = {
  /** The beginner board with the pieces it starts with. */
  beginner: position(
    'fixed',
    fixedBoard,
    0,
    [
      { settlements: [31, 40], cities: [], roads: [46, 57] },
      { settlements: [9, 39], cities: [], roads: [14, 55] },
      { settlements: [17, 19], cities: [], roads: [21, 25] },
      { settlements: [29, 41], cities: [], roads: [42, 59] },
    ],
    { type: 'roll', turn: turn(1) }
  ),
  /** Four players, close to the end. */
  late: position(
    'fixed',
    fixedBoard,
    14,
    [
      {
        settlements: [40, 48, 50],
        cities: [31, 32, 42],
        roads: [43, 44, 46, 47, 48, 51, 53, 56, 57, 61, 63, 65, 71],
      },
      { settlements: [18, 39], cities: [8, 9, 47], roads: [8, 13, 14, 20, 55, 62] },
      {
        settlements: [6, 15, 28],
        cities: [17, 19],
        roads: [9, 12, 15, 16, 17, 19, 21, 22, 25, 30, 34, 37, 40],
      },
      {
        settlements: [30, 41],
        cities: [29, 49],
        roads: [26, 28, 35, 36, 41, 42, 45, 50, 52, 58, 59, 60, 64],
      },
    ],
    { type: 'main', turn: turn(61), dice: [4, 3], trade: { offer: null, proposals: [] } }
  ),
  crowded: full,
  /** The same land without a piece, to compare the pictures of both. */
  cleared: {
    ...full,
    public: {
      ...full.public,
      buildings: BOARD.corners.map(() => null),
      roads: BOARD.edges.map(() => null),
    },
  },
  /** A random board before the first settlement. */
  empty: position(
    'variable',
    variableBoard,
    4,
    [0, 1, 2, 3].map(() => ({ settlements: [], cities: [], roads: [] })),
    { type: 'setup_settlement', first: 0, round: 1, active: 0 }
  ),
  /** The expansion Voyages in the middle of a game, for 4 and for 6 players. */
  voyagesSmall: voyagesSmall as SeatView,
  voyagesLarge: voyagesLarge as SeatView,
  voyagesFull: fullest(voyagesLarge as SeatView),
  voyagesFullSmall: fullest(voyagesSmall as SeatView),
} satisfies Record<string, SeatView>

export type PositionName = keyof typeof positions
