import { layoutOf } from '@/features/board/geometry'
import { Sprite } from '@/features/board/Sprite'
import type { Density } from '@/lib/art'
import type { Board } from '@/lib/engine/contract'

/** Under the land of an archipelago: sand and foam around each hex, then the fairs and the fog. */
export function Ground({ board, density }: { board: Board; density: Density }) {
  const { hexCentres } = layoutOf(board)
  let fairs = 0
  return (
    <>
      {board.hexes.map(
        ({ type }, hex) =>
          type !== 'sea' &&
          type !== 'fog' && (
            <Sprite key={hex} name="tiles/shore" {...hexCentres[hex]} density={density} />
          )
      )}
      {board.hexes.map(({ type }, hex) => {
        if (type === 'fog') {
          return <Sprite key={hex} name="tiles/fog" {...hexCentres[hex]} density={density} />
        }
        if (type !== 'fair') return null
        const name = fairs++ % 2 ? 'tiles/fair-b' : 'tiles/fair-a'
        return <Sprite key={hex} name={name} {...hexCentres[hex]} density={density} />
      })}
    </>
  )
}
