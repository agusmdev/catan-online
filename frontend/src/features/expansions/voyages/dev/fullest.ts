import { layoutOf } from '@/features/board/geometry'
import { NUMBERS } from '../rules'
import type { HexContent, SeatView, VoyagesCargo } from '@/lib/engine/contract'

/** On the three ships of each player. */
const CARGO: VoyagesCargo[][] = [
  [{ type: 'settlers' }, { type: 'crew' }],
  [{ type: 'crate', resource: 'wheat' }, { type: 'bloom' }, { type: 'crew' }],
  [{ type: 'bloom' }, { type: 'crew' }],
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
    return content.type === 'den'
      ? { ...content, crews: players.map((_, seat) => (seat < content.strength - 1 ? 1 : 0)) }
      : content
  })
  const isLand = (hex: number) => hexes[hex].type === 'land'
  const isSea = (hex: number) => hexes[hex].type === 'sea'

  const buildings: SeatView['public']['buildings'] = map.corners.map(() => null)
  const left = players.map(() => ({ wharf: NUMBERS.wharves, settlement: NUMBERS.settlements }))
  for (const { corner, hexes: around, neighbours } of map.corners) {
    if (!around.some(isLand) || neighbours.some(other => buildings[other])) continue
    const piece = around.some(isSea) ? 'wharf' : 'settlement'
    const seat = left.findIndex(own => own[piece] > 0)
    if (seat < 0) continue
    left[seat][piece]--
    buildings[corner] = { seat, piece }
  }
  let paved = 0
  const roads = map.edges.map(({ hexes: around }) =>
    around.some(isLand) && paved < NUMBERS.roads * players.length ? paved++ % players.length : null
  )
  const seas = hexes.flatMap((_, hex) => (isSea(hex) ? hex : []))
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
          raiders: expansion.game.raiders.map((_, raider) => seas[middle + raider * 2]),
          players: expansion.game.players.map(player => ({
            ...player,
            ships: CARGO.map((cargo, ship) => ({ hex: seas[middle + ship], cargo })),
          })),
        },
      },
    },
  }
}
