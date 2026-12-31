import type { Place } from '@/features/board/geometry'
import { t } from '@/i18n/es'
import type { PublicView } from '@/lib/engine/contract'
import { caravanasOf } from './rules'
import { thingsOf } from './things'

const text = t.caravanas.board

/** Everything that flat.tsx paints, in words and in the same order. */
export function describe(
  view: PublicView,
  colours: string[],
  placeName: (place: Place) => string
): { title: string; sentences: string[] } {
  const things = thingsOf(view)
  const corner = (id: number) => placeName({ at: 'corner', id })
  const edge = (id: number) => placeName({ at: 'edge', id })
  const hex = (id: number) => placeName({ at: 'hex', id })
  const { river, lakes, settlers, caravan, fair, nextFair } = things
  const scenario = caravanasOf(view)?.table.type ?? 'open_road'
  return {
    title: text.title(t.caravanas.scenarios[scenario].name),
    sentences: [
      ...(river.length > 0
        ? [
            `${text.river(river.length)} ${river.map(edge).join('; ')}`,
            ...(lakes.length > 0 ? [text.lakes(lakes.length)] : []),
          ]
        : []),
      ...things.bridges.map(({ seat, edge: id }) => text.bridge(colours[seat], edge(id))),
      ...things.mills.map(({ seat, corner: id }) => text.mill(colours[seat], corner(id))),
      ...(caravan === null ? [] : [text.caravan(corner(caravan))]),
      ...(fair === null ? [] : [text.fair(hex(fair))]),
      ...(nextFair === null ? [] : [text.nextFair(hex(nextFair))]),
      ...things.raiders.map(({ hex: id, count }) => text.raiders(count, hex(id))),
      ...things.beacons.map(({ hex: id, seat }) => text.beacon(colours[seat], hex(id))),
      ...things.riders.map(({ edge: id, seat, rode }) => text.rider(colours[seat], rode, edge(id))),
      ...things.workshops.map(({ corner: at, id }) => text.workshop(id, corner(at))),
      ...things.wagons.map(({ corner: at, seat, load }) =>
        text.wagon(
          colours[seat],
          load.map(({ origin, destination }) => text.goods(origin, destination)),
          corner(at)
        )
      ),
      ...things.paved.map(id => text.paved(edge(id))),
      ...settlers.settlements.map(id => text.settlersSettlement(corner(id))),
      ...settlers.roads.map(id => text.settlersRoad(edge(id))),
    ],
  }
}
