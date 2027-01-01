import type { Place } from '@/features/board/geometry'
import type { PublicView } from '@/lib/engine/contract'
import { citiesOf, murallasOf, namedOf } from './facts'
import { words } from './texts'

const text = words.table

/** Everything that flat.tsx paints, in words. */
export function describe(
  view: PublicView,
  colours: string[],
  placeName: (place: Place) => string
): { title: string; sentences: string[] } {
  const all = murallasOf(view)
  if (!all) return { title: text.title, sentences: [] }
  return {
    title: text.title,
    sentences: [
      ...citiesOf(view).map(({ corner, seat, ...city }) =>
        text.city({
          ...city,
          colour: colours[seat],
          place: placeName({ at: 'corner', id: corner }),
          isNamed: namedOf(view) === corner,
        })
      ),
      ...all.banners.map(({ seat, hex, rank }) =>
        text.banner(colours[seat], rank, placeName({ at: 'hex', id: hex }))
      ),
    ],
  }
}
