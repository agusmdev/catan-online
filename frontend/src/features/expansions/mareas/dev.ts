/** The corsair beside each thing that may share its hex, for the developer page /dev/tablero3d and its spec. */
import { layoutOf } from '@/features/board/geometry'
import { t } from '@/i18n/es'
import type { HexContent, MareasScene, Port, SeatView } from '@/lib/engine/contract'

/** Row by row. A letter is a terrain, `~` the sea. */
const ROWS = '~~~~~ ~~~~~~ FP~~~HW MW~~~~FP HF~~~WM ~~~~~~ ~~~~~'
const LAND: Record<string, HexContent> = {
  F: { type: 'land', terrain: 'forest', number: 5 },
  P: { type: 'land', terrain: 'pasture', number: 9 },
  H: { type: 'land', terrain: 'hills', number: 4 },
  W: { type: 'land', terrain: 'fields', number: 10 },
  M: { type: 'land', terrain: 'mountains', number: 3 },
}
const hexes = [...ROWS.replaceAll(' ', '')].map(
  (letter): HexContent => LAND[letter] ?? { type: 'sea' }
)
const { map } = layoutOf({ hexes })
/** In the middle of the board, and beside the western island. */
const OPEN = 21
const COAST = 13

const NONE = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }
const NO_CARDS = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }

function position(scene: MareasScene, corsair: number, ports: Port[] = []): SeatView {
  const some = 'two_or_more' as const
  const { edges } = map.hexes[corsair]
  const harbours = ports.map(({ edge }) => edge)
  return {
    type: 'seat',
    seat: 0,
    own: { resources: NONE, development: NO_CARDS, development_new: NO_CARDS, points: 0 },
    public: {
      rules_version: 1,
      mode: 'variable',
      board: { hexes, ports },
      robber: 11,
      buildings: map.corners.map(() => null),
      roads: map.edges.map(() => null),
      players: (['blue', 'red', 'orange'] as const).map((colour, seat) => ({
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
      phase: {
        type: 'main',
        turn: { number: 30, first: 0, active: 0, development_played: false },
        dice: [4, 3],
        trade: { offer: null, proposals: [] },
      },
      must_act: [0],
      expansion: {
        type: 'mareas',
        scene,
        // A ship on each edge of the corsair's hex: they need their place too.
        ships: map.edges.map(({ edge }) =>
          edges.includes(edge) && !harbours.includes(edge) ? edges.indexOf(edge) % 3 : null
        ),
        moved: 0,
        corsair,
        flags: [],
        points_to_win: 14,
      },
    },
  }
}

const harbour = map.hexes[COAST].edges.find(edge => map.edges[edge].coast)!

export const scenarios = {
  mareas_crag: position(
    { type: 'penon', crag: OPEN, left: 5, hits: [0, 0, 0], rammed: false },
    OPEN
  ),
  mareas_light: position({ type: 'faros', lights: [{ hex: OPEN, seat: 1 }] }, OPEN),
  mareas_harbour: position({ type: 'archipielago' }, COAST, [{ type: 'any', edge: harbour }]),
} satisfies Record<string, SeatView>

const { name, scenarios: texts } = t.mareas
export const scenarioNames: Record<keyof typeof scenarios, string> = {
  mareas_crag: texts.penon.name,
  mareas_light: texts.faros.name,
  mareas_harbour: name,
}

/** The same table with the corsair far away, on the last hex. */
export const withCorsairAway = (view: SeatView): SeatView =>
  view.public.expansion?.type === 'mareas'
    ? {
        ...view,
        public: {
          ...view.public,
          expansion: { ...view.public.expansion, corsair: hexes.length - 1 },
        },
      }
    : view
