import { layoutOf } from '@/features/board/geometry'
import { NUMBERS } from '../rules'
import type { HexContent, SeatView, VoyagesCargo } from '@/lib/engine/contract'

/** On the four ships of each player. */
const CARGO: VoyagesCargo[][] = [
  [{ type: 'settlers' }, { type: 'crew' }],
  [{ type: 'crate', resource: 'wheat' }, { type: 'bloom' }, { type: 'crew' }],
  [{ type: 'bloom' }, { type: 'crew' }, { type: 'crew' }],
  [{ type: 'crate', resource: 'ore' }, { type: 'settlers' }],
]
const TERRAINS = ['forest', 'mountains', 'pasture', 'fields', 'hills'] as const

/**
 * The most that a table of Voyages can show, to measure it: every hex is charted, all pieces stand
 * and every ship is loaded. All ships share as few hexes as they can. No real game comes here.
 */
export function fullest(view: SeatView): SeatView {
  const { board, players, expansion } = view.public
  if (expansion?.type !== 'voyages') return view
  const { map } = layoutOf(board)
  const hexes = board.hexes.map((content, hex): HexContent => {
    if (content.type === 'uncharted')
      return { type: 'land', terrain: TERRAINS[hex % TERRAINS.length], number: 8 }
    return content.type === 'den' ? { ...content, holder: hex % players.length, crews: 2 } : content
  })
  const isLand = (hex: number) => hexes[hex].type === 'land'
  const seas = hexes.flatMap(({ type }, hex) => (type === 'sea' ? hex : []))
  // The corners of the map name only the land around them.
  const coast = new Set(seas.flatMap(hex => map.hexes[hex].corners))

  const buildings: SeatView['public']['buildings'] = map.corners.map(() => null)
  const left = players.map(() => ({ wharf: NUMBERS.wharves, settlement: NUMBERS.settlements }))
  for (const { corner, hexes: around, neighbours } of map.corners) {
    if (!around.some(isLand) || neighbours.some(other => buildings[other])) continue
    const piece = coast.has(corner) ? 'wharf' : 'settlement'
    const seat = left.findIndex(own => own[piece] > 0)
    if (seat < 0) continue
    left[seat][piece]--
    buildings[corner] = { seat, piece }
  }
  let paved = 0
  const roads = map.edges.map(({ hexes: around }) =>
    around.some(isLand) && paved < NUMBERS.roads * players.length ? paved++ % players.length : null
  )
  const middle = Math.floor(seas.length / 2)
  return {
    ...view,
    public: {
      ...view.public,
      board: { ...board, hexes },
      buildings,
      roads,
      expansion: {
        ...expansion,
        game: {
          ...expansion.game,
          raiders: expansion.game.raiders.map((raider, number) => ({
            ...raider,
            hex: seas[middle + number * 2],
          })),
          fevers: hexes
            .flatMap(({ type }, hex) => (type === 'land' ? hex : []))
            .slice(0, NUMBERS.fevers_most_large),
          players: expansion.game.players.map(player => ({
            ...player,
            ships: CARGO.map((cargo, ship) => ({ hex: seas[middle + ship], cargo, sailed: 0 })),
          })),
        },
      },
    },
  }
}
