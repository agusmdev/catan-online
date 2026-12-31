/** The page of Voyages on the flat board. What lies on it is in Layer.tsx. */
import { layoutOf } from '@/features/board/geometry'
import { Sprite } from '@/features/board/Sprite'
import type { Density } from '@/lib/art'
import type { Board } from '@/lib/engine/contract'
import type { FlatParts } from '../parts'
import { Ground } from './Layer'

/** Hexes of the frame for 5 and 6 players. */
const LARGE = 65

/**
 * The coast of what somebody has seen. A hex that nobody has seen shows none, and its picture covers
 * that of its neighbours. All the shallow water first, or it would cover the sand next to it.
 */
function Shore({ board, density }: { board: Board; density: Density }) {
  const { hexCentres } = layoutOf(board)
  return (['voyages/shallows', 'voyages/shore'] as const).map(name =>
    board.hexes.map(
      ({ type }, hex) =>
        type !== 'sea' &&
        type !== 'uncharted' && (
          <Sprite key={`${name}-${hex}`} name={name} {...hexCentres[hex]} density={density} />
        )
    )
  )
}

export const flat: FlatParts = {
  art: 'voyages',
  page: ({ hexes }) =>
    hexes.length === LARGE ? 'board/page-voyages-large' : 'board/page-voyages-small',
  Shore,
  Ground,
}
