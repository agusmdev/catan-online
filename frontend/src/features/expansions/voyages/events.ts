/** What each event of Voyages shows and sounds like, beside its sentence. */
import type { Place } from '@/features/board/geometry'
import type { SoundName } from '@/features/game/sound/files'
import type { Resource, Seat, VoyagesEvent } from '@/lib/engine/contract'
import type { VoyagesSound } from './sounds'

export function soundOf(event: VoyagesEvent): VoyagesSound | SoundName | null {
  switch (event.type) {
    case 'wharf_built':
    case 'founded':
      return 'settlement'
    case 'ship_built':
    case 'sailed':
      return 'ship-sails'
    case 'silver_paid':
    case 'card_bought':
    case 'wind_bought':
      return 'silver'
    case 'loaded':
      return 'cargo-loaded'
    case 'thrown_away':
    case 'crew_landed':
      return 'cargo-unloaded'
    // The first ship that sails is heard.
    case 'sail_set':
      return null
    case 'hexes_charted':
      return 'hex-charted'
    case 'den_fell':
      return 'den-falls'
    case 'crate_given':
      return event.befriended ? 'village-befriended' : 'cargo-unloaded'
    case 'bloom_picked':
      return 'bloom-picked'
    case 'bloom_delivered':
      return 'bloom-delivered'
    case 'raider_moved':
      return 'raider-appears'
    case 'raider_chased':
      return event.driven_off ? 'chase-won' : 'chase-lost'
    case 'banner_taken':
      return 'banner-taken'
  }
}

/** Where it happened. Some events name a ship alone: the ring stays where the ship arrived before. */
export function placeOf(event: VoyagesEvent): (Place & { isNew?: boolean }) | null {
  switch (event.type) {
    case 'wharf_built':
      return { at: 'corner', id: event.corner }
    case 'founded':
      return { at: 'corner', id: event.corner, isNew: true }
    case 'ship_built':
    case 'crew_landed':
    case 'den_fell':
    case 'crate_given':
    case 'bloom_picked':
    case 'raider_moved':
      return { at: 'hex', id: event.hex }
    case 'sailed':
      return { at: 'hex', id: event.way[event.way.length - 1] }
    default:
      return null
  }
}

export const cardsOf = (event: VoyagesEvent): { seat: Seat; card: Resource }[] =>
  event.type === 'card_bought' ? [{ seat: event.seat, card: event.resource }] : []

/** Said aloud only when there is time: the board and the state say it too. */
export const isMinor = ({ type }: VoyagesEvent) =>
  type === 'sail_set' || type === 'sailed' || type === 'wind_bought' || type === 'loaded'
