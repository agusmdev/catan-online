import type { Place } from '@/features/board/geometry'
import { t } from '@/i18n/es'
import type { MurallasRank, PublicView } from '@/lib/engine/contract'
import { BRANCHES, canAct, murallasOf } from './facts'

const text = t.murallas.board

/** Everything that flat.tsx paints, in words. */
export function describe(
  view: PublicView,
  colours: string[],
  placeName: (place: Place) => string
): { title: string; sentences: string[] } {
  const all = murallasOf(view)
  if (!all) return { title: text.title, sentences: [] }
  const at = (id: number) => placeName({ at: 'corner', id })
  const ownerOf = (corner: number) => colours[view.buildings[corner]?.seat ?? 0]
  return {
    title: text.title,
    sentences: [
      ...all.banners.map(banner =>
        text.banner(
          colours[banner.seat],
          banner.rank as Extract<MurallasRank, 1 | 2 | 3>,
          banner.ready,
          canAct(view, banner),
          at(banner.corner)
        )
      ),
      ...all.walls.map(corner => text.wall(ownerOf(corner), at(corner))),
      ...all.ruins.map(corner => text.ruin(ownerOf(corner), at(corner))),
      ...BRANCHES.flatMap(branch => {
        const landmark = all.landmarks[branch]
        return landmark ? text.landmark(branch, colours[landmark.seat], at(landmark.corner)) : []
      }),
    ],
  }
}
