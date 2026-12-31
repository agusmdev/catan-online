/**
 * Everything of Caravanas that lies or stands on the board, and where: plain data from the view, with
 * no picture in it. The flat board, the 3D board and the board in words all begin here.
 */
import { layoutOf } from '@/features/board/geometry'
import type { CaravanasOrder, Corner, Edge, Hex, PublicView, Seat } from '@/lib/engine/contract'
import { caravanasOf, nextFairOf, riverOf, SETTLERS, workshopsOf } from './rules'

export interface Things {
  river: readonly Edge[]
  /** The hex that is a lake in place of the desert. */
  lakes: Hex[]
  bridges: { edge: Edge; seat: Seat }[]
  mills: { corner: Corner; seat: Seat }[]
  caravan: Corner | null
  fair: Hex | null
  /** Where the fair goes with the next round. */
  nextFair: Hex | null
  /** Bundles of cargo on the beach. */
  cargo: { hex: Hex; count: number }[]
  beacons: { hex: Hex; seat: Seat }[]
  riders: { edge: Edge; seat: Seat; rode: boolean }[]
  workshops: { corner: Corner; id: number }[]
  /** `place` counts the wagons on one corner, from 0. */
  wagons: { corner: Corner; seat: Seat; place: number; load: CaravanasOrder[] }[]
  paved: readonly Edge[]
  /** Of nobody (CF-DUEL-1). */
  settlers: { settlements: Corner[]; roads: Edge[] }
}

const NOTHING: Things = {
  river: [],
  lakes: [],
  bridges: [],
  mills: [],
  caravan: null,
  fair: null,
  nextFair: null,
  cargo: [],
  beacons: [],
  riders: [],
  workshops: [],
  wagons: [],
  paved: [],
  settlers: { settlements: [], roads: [] },
}

const made = new WeakMap<PublicView, Things>()

/** Every layer asks for the same view, so it is worked out once. */
export function thingsOf(view: PublicView): Things {
  const known = made.get(view)
  if (known) return known
  const things = { ...NOTHING, ...partOf(view) }
  made.set(view, things)
  return things
}

function partOf(view: PublicView): Partial<Things> {
  const table = caravanasOf(view)?.table
  const { roads, buildings, board } = view
  switch (table?.type) {
    case undefined:
    case 'open_road':
      return {}
    case 'duel':
      return {
        settlers: {
          roads: roads.flatMap((seat, edge) => (seat === SETTLERS ? [edge] : [])),
          settlements: buildings.flatMap((building, corner) =>
            building?.seat === SETTLERS ? [corner] : []
          ),
        },
      }
    case 'fair':
      return { fair: table.hex, nextFair: nextFairOf(view, table.hex) }
    case 'river_mills': {
      const river = riverOf(view)
      return {
        river,
        lakes: board.hexes.flatMap(({ type }, hex) => (type === 'desert' ? [hex] : [])),
        bridges: river.flatMap(edge => {
          const seat = roads[edge]
          return seat === null ? [] : [{ edge, seat }]
        }),
        mills: table.mills.flatMap(corner => {
          const seat = buildings[corner]?.seat
          return seat === undefined ? [] : [{ corner, seat }]
        }),
      }
    }
    case 'lanterns':
      return { caravan: table.caravan }
    case 'coast_fires':
      return {
        cargo: table.bundles.flatMap((count, hex) => (count > 0 ? [{ hex, count }] : [])),
        beacons: table.beacons.flatMap((seat, hex) => (seat === null ? [] : [{ hex, seat }])),
        riders: table.riders,
      }
    case 'workshops': {
      const standing = new Map<Corner, number>()
      return {
        workshops: workshopsOf(view).map((corner, id) => ({ corner, id })),
        paved: table.paved,
        // They leave the first workshop with the first turn. Before it all of them would hide it, just
        // when everybody chooses where to settle.
        wagons: ('turn' in view.phase ? table.wagons : []).map(({ corner, load }, seat) => {
          const place = standing.get(corner) ?? 0
          standing.set(corner, place + 1)
          return { corner, seat, place, load }
        }),
      }
    }
  }
}

/** Where the upright edge of a corner goes: the room beside it depends on that. */
export function sideOf({ board }: PublicView, corner: Corner): 'above' | 'below' {
  const { map } = layoutOf(board)
  const { hexes } = map.corners[corner]
  return map.hexes[hexes[0]].corners.indexOf(corner) % 2 === 0 ? 'above' : 'below'
}
