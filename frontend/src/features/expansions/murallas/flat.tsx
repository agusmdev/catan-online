/** Murallas on the flat board: landmark, city or ruin, wall, and the banners (assets/README.md). */
import { layoutOf } from '@/features/board/geometry'
import type { SpriteName } from '@/lib/art'
import type { FlatParts, Standing } from '../parts'
import { BRANCHES, canAct, murallasOf } from './facts'
import { bannerSprite } from './signs'

/** On the same corner a landmark is behind its city, and a wall before it. */
const BEHIND = -0.01
const BEFORE = 0.01
/** The banner that marches is chosen: `march-from:12`. */
export const FROM = 'march-from:'

export const flat: FlatParts = {
  art: 'murallas',
  building(view, corner) {
    const building = view.buildings[corner]
    return building && murallasOf(view)?.ruins.includes(corner)
      ? `murallas/ruin-${view.players[building.seat].colour}`
      : null
  },
  standing(view, placing) {
    const all = murallasOf(view)
    if (!all) return []
    const { cornerPoints } = layoutOf(view.board)
    const at = (corner: number, order = 0) => ({
      at: cornerPoints[corner],
      foot: cornerPoints[corner].y + order,
    })
    return [
      ...BRANCHES.flatMap((branch): Standing[] => {
        const landmark = all.landmarks[branch]
        const sprites: SpriteName[] = [`murallas/landmark-${branch}`]
        return landmark
          ? [{ key: `landmark-${branch}`, sprites, ...at(landmark.corner, BEHIND) }]
          : []
      }),
      ...all.walls.map(corner => ({
        key: `wall-${corner}`,
        sprites: ['murallas/wall' as const],
        ...at(corner, BEFORE),
      })),
      ...all.banners.map(banner => {
        const { corner, seat, rank, ready } = banner
        const isChosen = placing === FROM + corner
        return {
          key: `banner-${corner}`,
          sprites: [
            ...(isChosen ? [bannerSprite(rank, ready, 'selected')] : []),
            bannerSprite(rank, ready, view.players[seat].colour),
          ],
          ...at(corner),
          canAct: canAct(view, banner),
        }
      }),
    ]
  },
}
