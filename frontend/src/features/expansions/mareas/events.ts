/** What each event of Mareas shows and sounds like, beside its sentence. */
import type { Place } from '@/features/board/geometry'
import type { MareasEvent, PublicView, Resource, Seat } from '@/lib/engine/contract'
import { mareasOf } from './goal'
import type { MareasSound } from './sounds'

export const SIGN = {
  ship_built: 'ship',
  ship_moved: 'ship',
  corsair_moved: 'corsair',
  good_chosen: 'fair',
  flag_won: 'flag',
  fog_lifted: 'fog',
  light_lit: 'lighthouse',
  lair_struck: 'lair',
  lair_fallen: 'lair',
  prize_won: 'island',
} as const satisfies Record<MareasEvent['type'], string>

const SOUND = {
  ship_built: 'ship-build',
  ship_moved: 'ship-move',
  corsair_moved: 'corsair',
  good_chosen: 'good-chosen',
  flag_won: 'flag',
  fog_lifted: 'fog-lifts',
  light_lit: 'lighthouse',
  lair_struck: 'lair-strike',
  lair_fallen: 'lair-falls',
  prize_won: 'prize',
} as const satisfies Record<MareasEvent['type'], MareasSound>

/** The last strike sounds as the fall that comes with it. */
export const soundOf = (event: MareasEvent): MareasSound | null =>
  event.type === 'lair_struck' && event.left === 0 ? null : SOUND[event.type]

export function placeOf(event: MareasEvent, view: PublicView): Place | null {
  switch (event.type) {
    case 'ship_built':
    case 'ship_moved':
      return { at: 'edge', id: event.edge }
    case 'corsair_moved':
    case 'fog_lifted':
    case 'light_lit':
      return { at: 'hex', id: event.hex }
    case 'flag_won':
      return { at: 'corner', id: event.corner }
    case 'lair_struck':
    case 'lair_fallen': {
      const scene = mareasOf(view)?.scene
      return scene?.type === 'guarida' ? { at: 'hex', id: scene.lair } : null
    }
    default:
      return null
  }
}

/** The cards of fairs and of fog. */
export function cardsOf(event: MareasEvent): { seat: Seat; card: Resource }[] {
  if (event.type === 'good_chosen') return [{ seat: event.seat, card: event.resource }]
  if (event.type === 'fog_lifted' && event.card) return [{ seat: event.seat, card: event.card }]
  return []
}

/** Said aloud only when there is time: the board and the plates say it too. */
export const isMinor = ({ type }: MareasEvent) => type === 'ship_moved' || type === 'good_chosen'
