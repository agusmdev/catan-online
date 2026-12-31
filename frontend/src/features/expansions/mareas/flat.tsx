/** Mareas on the flat board. The places are those of assets/README.md, "Mareas". */
import { layoutOf } from '@/features/board/geometry'
import { Sprite } from '@/features/board/Sprite'
import { BOARD_ART, type Density } from '@/lib/art'
import type { Board, Colour, PublicView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { FlatParts, PieceSpot, Standing } from '../parts'
import { mareasOf } from './goal'
import { MOVES_TO } from './places'

const isLand = ({ type }: Board['hexes'][number]) => type !== 'sea' && type !== 'fog'

/** The coast of every island. All the shallow water first, or it would cover the sand next to it. */
function Shore({ board, density }: { board: Board; density: Density }) {
  const { hexCentres } = layoutOf(board)
  return (['tiles/shallows', 'tiles/shore'] as const).map(name =>
    board.hexes.map(
      (content, hex) =>
        isLand(content) && (
          <Sprite key={`${name}-${hex}`} name={name} {...hexCentres[hex]} density={density} />
        )
    )
  )
}

/** Fairs, fog, lighthouses and the lair. */
function Ground({ view, density }: { view: PublicView; density: Density }) {
  const mareas = mareasOf(view)
  if (!mareas) return null
  const { scene } = mareas
  const { hexCentres } = layoutOf(view.board)
  const { hexes } = view.board
  const fairs = hexes.flatMap(({ type }, hex) => (type === 'fair' ? [hex] : []))
  const fog = hexes.flatMap(({ type }, hex) => (type === 'fog' ? [hex] : []))
  const lights = scene.type === 'faros' ? scene.lights : []
  return (
    <>
      {fog.map(hex => (
        <Sprite key={hex} name="tiles/fog" {...hexCentres[hex]} density={density} />
      ))}
      {fairs.map((hex, i) => (
        <Sprite
          key={hex}
          name={i % 2 ? 'tiles/fair-b' : 'tiles/fair-a'}
          {...hexCentres[hex]}
          density={density}
        />
      ))}
      {lights.map(({ hex, seat }) => (
        <Sprite
          key={hex}
          name={`sea/lighthouse-${seat === null ? 'dark' : view.players[seat].colour}`}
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
    </>
  )
}

/** The ships, which lie on the edges as roads do. */
export function Layer({
  view,
  density,
  placing,
}: {
  view: PublicView
  density: Density
  placing: string | null
}) {
  const { edgeMiddles, edgeRuns } = layoutOf(view.board)
  return mareasOf(view)?.ships.map(
    (seat, edge) =>
      seat !== null && (
        <div
          key={edge}
          data-piece={`ship-${edge}`}
          // It turns pale while the player chooses where it goes.
          className={cn(placing === `${MOVES_TO}${edge}` && 'opacity-50')}
        >
          <Sprite
            name={`pieces/ship-${view.players[seat].colour}-${edgeRuns[edge]}`}
            {...edgeMiddles[edge]}
            density={density}
          />
        </div>
      )
  )
}

/** Where the corsair stands in a hex: aside if something else is there. */
function corsairPoint(view: PublicView, hex: number) {
  const { hexCentres, map } = layoutOf(view.board)
  const scene = mareasOf(view)?.scene
  const isShared =
    view.board.ports.some(({ edge }) => map.hexes[hex].edges.includes(edge)) ||
    (scene?.type === 'faros' && scene.lights.some(light => light.hex === hex)) ||
    (scene?.type === 'guarida' && scene.lair === hex)
  const [dx, dy] = BOARD_ART.corsair[isShared ? 'beside' : 'alone']
  return { x: hexCentres[hex].x + dx, y: hexCentres[hex].y + dy }
}

/** Flags are painted just after their building. */
const AFTER = 0.001

function standing(view: PublicView, placing: string | null): Standing[] {
  const mareas = mareasOf(view)
  if (!mareas) return []
  const { cornerPoints } = layoutOf(view.board)
  const { corsair, flags } = mareas
  const things: Standing[] = flags.map(({ corner, seat }) => ({
    key: `flag-${corner}`,
    sprites: [`pieces/flag-${view.players[seat].colour}`],
    at: cornerPoints[corner],
    foot: cornerPoints[corner].y + AFTER,
  }))
  if (corsair !== null) {
    const at = corsairPoint(view, corsair)
    things.push({
      key: 'corsair',
      sprites: ['pieces/corsair'],
      at,
      foot: at.y,
      isLeaving: placing === 'corsair',
    })
  }
  return things
}

export const flat: FlatParts = {
  art: 'mareas',
  page: ({ hexes }) =>
    hexes.length === 58 ? 'board/page-mareas-large' : 'board/page-mareas-small',
  Shore,
  Ground,
  standing,
}

/** Where a ship or the corsair may go, or goes. */
export function Ghost({
  spot: { at, id, piece },
  view,
  colour,
  density,
}: {
  spot: PieceSpot
  view: PublicView
  colour: Colour
  density: Density
}) {
  const { edgeMiddles, edgeRuns } = layoutOf(view.board)
  if (at === 'hex') {
    return <Sprite name="pieces/corsair" {...corsairPoint(view, id)} density={density} />
  }
  // The ship that moves stands there already.
  if (piece === 'ship-from') return null
  return (
    <Sprite name={`pieces/ship-${colour}-${edgeRuns[id]}`} {...edgeMiddles[id]} density={density} />
  )
}
