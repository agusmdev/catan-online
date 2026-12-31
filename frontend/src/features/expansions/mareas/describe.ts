import type { Place } from '@/features/board/geometry'
import { t } from '@/i18n/es'
import type { PublicView } from '@/lib/engine/contract'
import { mareasOf, shipsOf } from './goal'

const text = t.mareas.board

/** Everything that flat.tsx paints, in words. Fairs and fog are among the hexes of the board. */
export function describe(
  view: PublicView,
  colours: string[],
  placeName: (place: Place) => string
): { title: string; sentences: string[] } {
  const mareas = mareasOf(view)
  if (!mareas) return { title: '', sentences: [] }
  const { scene, corsair, flags } = mareas
  const hex = (id: number) => placeName({ at: 'hex', id })
  return {
    title: text.title(t.mareas.scenarios[scene.type].name),
    sentences: [
      ...view.players.flatMap(({ seat }) => {
        const ships = shipsOf(mareas, seat).map(id => placeName({ at: 'edge', id }))
        return ships.length > 0 ? [text.ships(colours[seat], ships)] : []
      }),
      ...(corsair === null ? [] : [text.corsair(hex(corsair))]),
      ...flags.map(({ corner, seat }) =>
        text.flag(colours[seat], placeName({ at: 'corner', id: corner }))
      ),
      ...(scene.type === 'faros'
        ? scene.lights.map(({ hex: id, seat }) =>
            text.light(seat === null ? null : colours[seat], hex(id))
          )
        : []),
      ...(scene.type === 'guarida' ? [text.lair(scene.left, hex(scene.lair))] : []),
    ],
  }
}
