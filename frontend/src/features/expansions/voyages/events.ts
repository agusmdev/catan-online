/** What each event of Voyages shows and sounds like, beside its sentence. */
import type { Place } from '@/features/board/geometry'
import {
  RESOURCE_VALUES,
  type Resource,
  type ResourceCounts,
  type Seat,
  type VoyagesEvent,
} from '@/lib/engine/contract'
import type { VoyagesSound } from './sounds'

const SOUNDS: Record<VoyagesEvent['type'], VoyagesSound> = {
  wharf_built: 'wharf-raised',
  ship_built: 'ship-launched',
  loaded: 'cargo-loaded',
  thrown_away: 'cargo-loaded',
  sailed: 'ship-sails',
  hex_charted: 'hex-charted',
  founded: 'coast-founded',
  den_stormed: 'den-stormed',
  crew_landed: 'crew-landed',
  crate_given: 'crate-given',
  favour_used: 'favour-used',
  bloom_picked: 'bloom-picked',
  blooms_opened: 'blooms-open',
  cured: 'fever-cured',
  raider_moved: 'raider-moves',
  raider_robbed: 'hoard-grows',
  hoard_buried: 'hoard-grows',
  raider_chased: 'raider-chased',
  fever_came: 'fever-comes',
}

export const soundOf = ({ type }: VoyagesEvent): VoyagesSound => SOUNDS[type]

/** Where it happened. Some events name a ship alone: the ring stays where the ship arrived before. */
export function placeOf(event: VoyagesEvent): (Place & { isNew?: boolean }) | null {
  switch (event.type) {
    case 'wharf_built':
      return { at: 'corner', id: event.corner }
    case 'founded':
      return { at: 'corner', id: event.corner, isNew: true }
    case 'ship_built':
    case 'den_stormed':
    case 'crew_landed':
    case 'crate_given':
    case 'bloom_picked':
    case 'cured':
    case 'hex_charted':
    case 'raider_moved':
    case 'fever_came':
      return { at: 'hex', id: event.hex }
    case 'sailed':
      return { at: 'hex', id: event.way[event.way.length - 1] }
    default:
      return null
  }
}

const oneByOne = (seat: Seat, cards: ResourceCounts): { seat: Seat; card: Resource }[] =>
  RESOURCE_VALUES.flatMap(card => Array.from({ length: cards[card] }, () => ({ seat, card })))

/** Cards that come to a hand: the harvest of the Veluma, and the hoard of a raider. */
export function cardsOf(event: VoyagesEvent): { seat: Seat; card: Resource }[] {
  if (event.type === 'raider_chased') return oneByOne(event.seat, event.hoard)
  // What the Oskani bring is in a crate already.
  if (event.type === 'favour_used' && event.people === 'veluma')
    return oneByOne(event.seat, event.cards)
  return []
}

/** Said aloud only when there is time: the board and the state say it too. */
export const isMinor = ({ type }: VoyagesEvent) =>
  type === 'sailed' || type === 'loaded' || type === 'blooms_opened'
