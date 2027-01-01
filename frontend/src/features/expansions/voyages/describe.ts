import type { Place } from '@/features/board/geometry'
import { t } from '@/i18n/es'
import type { PublicView } from '@/lib/engine/contract'

const text = t.voyages.board

/** The ships, garrisons, fevers and raiders that Layer.tsx paints, in words. The sites are among the hexes of the board. */
export function describe(
  view: PublicView,
  colours: string[],
  placeName: (place: Place) => string
): { title: string; sentences: string[] } {
  if (view.expansion?.type !== 'voyages') return { title: '', sentences: [] }
  const { scenario, players, raiders, fevers } = view.expansion.game
  const hex = (id: number) => placeName({ at: 'hex', id })
  return {
    title: t.voyages.scenarios[scenario].name,
    sentences: [
      ...players.flatMap(({ ships }, seat) =>
        ships.map((ship, number) => text.ship(colours[seat], number + 1, hex(ship.hex), ship.cargo))
      ),
      ...view.board.hexes.flatMap((content, id) => {
        if (content.type !== 'den') return []
        const { holder, crews } = content
        return holder === null ? [] : [text.garrison(hex(id), colours[holder], crews)]
      }),
      ...fevers.map(id => text.fever(hex(id))),
      ...raiders.map(raider =>
        text.raider(raider.hex === null ? null : hex(raider.hex), raider.hoard)
      ),
    ],
  }
}
