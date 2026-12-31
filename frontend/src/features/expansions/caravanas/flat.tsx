/** Caravanas on the flat board: the pictures of `thingsOf`, at the places of assets/README.md. */
import { layoutOf, type Point } from '@/features/board/geometry'
import { Picture, Sprite } from '@/features/board/Sprite'
import { BOARD_ART, type Density, type SpriteName } from '@/lib/art'
import type { Corner, PublicView } from '@/lib/engine/contract'
import type { FlatParts, Standing } from '../parts'
import { sideOf, thingsOf } from './things'

const PLACES = BOARD_ART.caravanas
/** What stands beside a building is painted over it. */
const BESIDE = 0.02

interface LayerProps {
  view: PublicView
  density: Density
}

/** The river with its banks, the lake in place of the desert, and where the fair goes next. */
function Ground({ view, density }: LayerProps) {
  const { edgeMiddles, edgeRuns, hexCentres } = layoutOf(view.board)
  const { river, lakes, nextFair } = thingsOf(view)
  // All banks first, so that stretches which share a corner become one river.
  return (
    <>
      {lakes.map(hex => (
        <Sprite key={hex} name="caravanas/lake" {...hexCentres[hex]} density={density} />
      ))}
      {nextFair !== null && (
        // Pale and on the ground: it is not there yet, and what stands there is painted over it.
        <div data-thing="next-fair" className="opacity-45">
          <Picture name="caravanas/fair" {...hexCentres[nextFair]} density={density} />
        </div>
      )}
      {(['river-bank', 'river'] as const).map(part =>
        river.map(edge => (
          <Picture
            key={`${part}-${edge}`}
            name={`caravanas/${part}-${edgeRuns[edge]}`}
            {...edgeMiddles[edge]}
            density={density}
          />
        ))
      )}
    </>
  )
}

/** The paving lies on its road and leaves the mark of the player in view. */
export function Layer({ view, density }: LayerProps) {
  const { edgeMiddles, edgeRuns } = layoutOf(view.board)
  return thingsOf(view).paved.map(edge => (
    <Sprite
      key={edge}
      name={`caravanas/paving-${edgeRuns[edge]}`}
      {...edgeMiddles[edge]}
      density={density}
    />
  ))
}

const beside = ({ x, y }: Point, [dx, dy]: readonly number[]): Point => ({ x: x + dx, y: y + dy })

/** Where the caravan stands: a little aside where there is a building. */
export function caravanPoint(view: PublicView, corner: Corner): Point {
  const way = view.buildings[corner] ? sideOf(view, corner) : 'free'
  return beside(layoutOf(view.board).cornerPoints[corner], PLACES.caravan[way])
}
export const millPoint = (view: PublicView, corner: Corner): Point =>
  beside(layoutOf(view.board).cornerPoints[corner], PLACES.mill[sideOf(view, corner)])
export function riderPoint(view: PublicView, edge: number): Point {
  const { edgeMiddles, edgeRuns } = layoutOf(view.board)
  return beside(edgeMiddles[edge], PLACES.rider[edgeRuns[edge]])
}
export const wagonPoint = (view: PublicView, corner: Corner, place: number): Point =>
  beside(layoutOf(view.board).cornerPoints[corner], PLACES.wagons[sideOf(view, corner)][place])

function standing(view: PublicView, placing: string | null): Standing[] {
  const { cornerPoints, hexCentres } = layoutOf(view.board)
  const things = thingsOf(view)
  const { players } = view
  const at = (point: Point, order = 0) => ({ at: point, foot: point.y + order })
  const { onTile } = PLACES
  const active = 'turn' in view.phase ? view.phase.turn.active : null
  const colourOf = (seat: number) => players[seat].colour
  return [
    ...things.workshops.map(({ corner, id }) => ({
      key: `workshop-${id}`,
      sprites: [`caravanas/workshop-${id + 1}` as SpriteName],
      ...at(cornerPoints[corner]),
    })),
    ...things.mills.map(({ corner }) => ({
      key: `mill-${corner}`,
      sprites: ['caravanas/mill' as const],
      ...at(millPoint(view, corner), BESIDE),
    })),
    ...(things.fair === null
      ? []
      : [
          {
            key: 'fair',
            sprites: ['caravanas/fair' as const],
            ...at(hexCentres[things.fair], onTile.fair),
          },
        ]),
    ...things.raiders.map(({ hex, count }) => ({
      key: `raiders-${hex}`,
      sprites: [`caravanas/raiders-${count}` as SpriteName],
      ...at(hexCentres[hex], onTile.raiders),
    })),
    ...things.beacons.map(({ hex, seat }) => ({
      key: `beacon-${hex}`,
      sprites: [`caravanas/beacon-${colourOf(seat)}` as const],
      ...at(hexCentres[hex], onTile.beacon),
    })),
    ...things.riders.map(({ edge, seat }) => ({
      key: `rider-${edge}`,
      sprites: [`caravanas/rider-${colourOf(seat)}` as const],
      ...at(riderPoint(view, edge)),
      isLeaving: placing === `ride-from:${edge}`,
    })),
    ...things.wagons.map(({ corner, seat, place, load }) => ({
      key: `wagon-${seat}`,
      sprites: [`caravanas/wagon-${colourOf(seat)}` as const],
      ...at(wagonPoint(view, corner, place), BESIDE),
      count: load.length,
      isLeaving: placing === 'drive' && seat === active,
    })),
    ...(things.caravan === null
      ? []
      : [
          {
            key: 'caravan',
            sprites: ['caravanas/caravan' as const],
            ...at(caravanPoint(view, things.caravan), BESIDE),
            isLeaving: placing === 'lead',
          },
        ]),
  ]
}

export const flat: FlatParts = {
  art: 'caravanas',
  Ground,
  road(view, edge) {
    const run = layoutOf(view.board).edgeRuns[edge]
    const { bridges, settlers } = thingsOf(view)
    if (settlers.roads.includes(edge)) return `caravanas/settler-road-${run}`
    const bridge = bridges.find(other => other.edge === edge)
    return bridge ? `caravanas/bridge-${view.players[bridge.seat].colour}-${run}` : null
  },
  building: (view, corner) =>
    thingsOf(view).settlers.settlements.includes(corner) ? 'caravanas/settler-settlement' : null,
  standing,
}
