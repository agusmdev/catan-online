/** What each event of Mareas shows and sounds like, beside its sentence. */
import type { Place } from '@/features/board/geometry'
import type { MareasEvent, PublicView } from '@/lib/engine/contract'
import { mareasOf } from './goal'
import type { MareasSound } from './sounds'

export const SIGN = {
  ship_built: 'ship',
  ship_moved: 'ship',
  corsair_moved: 'corsair',
  ship_captured: 'corsair',
  flag_won: 'flag',
  fog_lifted: 'fog',
  light_lit: 'lighthouse',
  fort_rammed: 'lair',
  fort_fallen: 'lair',
  prize_won: 'island',
} as const satisfies Record<MareasEvent['type'], string>

const SOUND = {
  ship_built: 'ship-build',
  ship_moved: 'ship-move',
  corsair_moved: 'corsair',
  ship_captured: 'ship-captured',
  flag_won: 'flag',
  fog_lifted: 'fog-lifts',
  light_lit: 'lighthouse',
  fort_rammed: 'lair-strike',
  fort_fallen: 'lair-falls',
  prize_won: 'prize',
} as const satisfies Record<MareasEvent['type'], MareasSound>

/** The last blow sounds as the fall that comes with it. */
export const soundOf = (event: MareasEvent): MareasSound | null =>
  event.type === 'fort_rammed' && event.left === 0 ? null : SOUND[event.type]

export function placeOf(event: MareasEvent, view: PublicView): Place | null {
  switch (event.type) {
    case 'ship_built':
    case 'ship_moved':
    case 'ship_captured':
      return { at: 'edge', id: event.edge }
    case 'corsair_moved':
    case 'fog_lifted':
    case 'light_lit':
      return { at: 'hex', id: event.hex }
    case 'flag_won':
      return { at: 'corner', id: event.corner }
    case 'fort_rammed':
    case 'fort_fallen': {
      const scene = mareasOf(view)?.scene
      return scene?.type === 'fortin' ? { at: 'hex', id: scene.fort } : null
    }
    default:
      return null
  }
}

/** Said aloud only when there is time: the board and the plates say it too. */
export const isMinor = ({ type }: MareasEvent) => type === 'ship_moved'
