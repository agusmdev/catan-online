/** Tables of Murallas for the developer page /dev/tablero3d and its specs. */
import { layoutOf } from '@/features/board/geometry'
import { t } from '@/i18n/es'
import {
  BOARD,
  MURALLAS_QUARTER_VALUES,
  type Corner,
  type Edge,
  type MurallasBanner,
  type MurallasQuarter,
  type MurallasView,
  type SeatView,
} from '@/lib/engine/contract'
import { murallasOf } from '../facts'
import { RULES } from '../rules'
import json from './examples.json'

const examples = json as unknown as Record<'llena' | 'seis', { view: SeatView }>

const wallsOf = ({ public: all }: SeatView): MurallasView => {
  const walls = murallasOf(all)
  if (!walls) throw new Error('not a table of Murallas')
  return walls
}

/**
 * As much as fits before somebody wins (R-MWIN-2): each player has 12 points, nearly all of them in
 * cities with a wall and three quarters, and all banners stand. The first ones have less, so that a
 * ruin, a settlement and the landmarks are there too: each model is a draw call.
 */
function fullest(view: SeatView): SeatView {
  const { board, robber, players } = view.public
  const { map } = layoutOf(board)
  const { pieces } = BOARD
  const taken = new Map<Corner, number>()
  const cityCount = players.length * pieces.city
  // Then a settlement for each of the two whose last city is not whole.
  const most = cityCount + 2
  for (const { corner, neighbours } of map.corners) {
    if (taken.size < most && !neighbours.some(other => taken.has(other))) {
      taken.set(corner, taken.size)
    }
  }
  const cities = [...taken].filter(([, index]) => index < cityCount).map(([corner]) => corner)
  const ruin = cities[5]
  const standing = cities.filter(corner => corner !== ruin)
  // A landmark is worth two whole cities less the quarters that make them so.
  const plain = cities.slice(-6)
  const everywhere = <Value>(value: (kind: MurallasQuarter, index: number) => Value) =>
    Object.fromEntries(
      MURALLAS_QUARTER_VALUES.map((kind, index) => [kind, value(kind, index)])
    ) as Record<MurallasQuarter, Value>
  const lands = map.hexes.flatMap((_, hex) => (hex === robber ? [] : [hex]))
  const banners = players.flatMap((_, seat) =>
    Array.from({ length: RULES.banners }, (_, index): MurallasBanner => {
      const rank = seat === 0 && index < 2 ? index + 1 : RULES.topRank
      return { hex: lands[index * 5 + (seat % 2)], seat, rank: rank as MurallasBanner['rank'] }
    })
  )
  const target = standing[2]
  return {
    ...view,
    public: {
      ...view.public,
      buildings: map.corners.map(({ corner }) => {
        const index = taken.get(corner)
        if (index === undefined) return null
        const piece = index < cityCount ? 'city' : 'settlement'
        return { seat: index % players.length, piece }
      }),
      roads: map.edges.map((_, edge: Edge) =>
        edge < players.length * pieces.road ? edge % players.length : null
      ),
      expansion: {
        ...wallsOf(view),
        quarters: everywhere(kind =>
          kind === 'fair' ? cities.filter(corner => !plain.includes(corner)) : cities
        ),
        landmarks: everywhere((_, index) => standing[index * 3]),
        walls: standing,
        ruins: [ruin],
        banners: banners.sort((a, b) => a.hex - b.hex || a.seat - b.seat),
        raid: { ...wallsOf(view).raid, day: 3, target },
      },
    },
  }
}

export const tables = {
  walls: examples.llena.view,
  walls_large: examples.seis.view,
  walls_full: fullest(examples.llena.view),
  walls_full_large: fullest(examples.seis.view),
} satisfies Record<string, SeatView>

export const tableNames: Record<keyof typeof tables, string> = t.dev.walls.tables

/** The same land and the same pieces of the base game: a ruin is a city again. */
export function withoutWalls(view: SeatView): SeatView {
  return { ...view, public: { ...view.public, expansion: undefined } }
}
