import { layoutOf } from '@/features/board/geometry'
import { Sprite } from '@/features/board/Sprite'
import type { PieceSpot } from '@/features/expansions/parts'
import type { Density } from '@/lib/art'
import type { Colour, PublicView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { MOVES_TO } from './places'

interface LayerProps {
  view: PublicView
  density: Density
  /** The piece whose place is being chosen. */
  placing: string | null
}

/** Everything that Mareas has on the water: lighthouses, the lair, ships and the corsair. */
export function Water({ view, density, placing }: LayerProps) {
  if (view.expansion?.type !== 'mareas') return null
  const { scene, ships, corsair } = view.expansion
  const { hexCentres, edgeMiddles, edgeRuns } = layoutOf(view.board)
  const colourOf = (seat: number) => view.players[seat].colour
  return (
    <>
      {scene.type === 'faros' &&
        scene.lights.map(({ hex, seat }) => (
          <Sprite
            key={hex}
            name={`sea/lighthouse-${seat === null ? 'dark' : colourOf(seat)}`}
            {...hexCentres[hex]}
            density={density}
          />
        ))}
      {scene.type === 'guarida' && (
        <Sprite
          name={scene.left > 0 ? 'sea/lair' : 'sea/lair-fallen'}
          {...hexCentres[scene.lair]}
          density={density}
        />
      )}
      {ships.map(
        (seat, edge) =>
          seat !== null && (
            <div
              key={edge}
              data-piece={`ship-${edge}`}
              // It turns pale while the player chooses where it goes.
              className={cn(placing === `${MOVES_TO}${edge}` && 'opacity-50')}
            >
              <Sprite
                name={`pieces/ship-${colourOf(seat)}-${edgeRuns[edge]}`}
                {...edgeMiddles[edge]}
                density={density}
              />
            </div>
          )
      )}
      {corsair !== null && (
        <div data-piece="corsair" className={cn(placing === 'corsair' && 'opacity-50')}>
          <Sprite name="pieces/corsair" {...hexCentres[corsair]} density={density} />
        </div>
      )}
    </>
  )
}

interface GhostProps {
  spot: PieceSpot
  view: PublicView
  colour: Colour
  density: Density
}

/** Where a ship or the corsair may go, or goes. */
export function Ghost({ spot: { at, id, piece }, view, colour, density }: GhostProps) {
  const { hexCentres, edgeMiddles, edgeRuns } = layoutOf(view.board)
  if (at === 'hex') return <Sprite name="pieces/corsair" {...hexCentres[id]} density={density} />
  // The ship that moves stands there already.
  if (piece === 'ship-from') return null
  return (
    <Sprite
      name={`pieces/ship-${colour}-${edgeRuns[id]}`}
      {...edgeMiddles[id]}
      density={density}
    />
  )
}
