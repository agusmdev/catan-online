/** What each event of Murallas shows and sounds like, beside its sentence. */
import type { Place } from '@/features/board/geometry'
import type { IconName } from '@/lib/art'
import {
  CARD_KIND_VALUES,
  type CardKind,
  type MurallasEvent,
  type Seat,
} from '@/lib/engine/contract'
import { RULES } from './rules'
import type { MurallasSound } from './sounds'

export const ICONS: Record<MurallasEvent['type'], IconName> = {
  good_made: 'murallas/works',
  quarter_opened: 'murallas/improve',
  landmark_built: 'murallas/improve',
  wall_built: 'murallas/wall',
  city_repaired: 'murallas/repair',
  banner_recruited: 'murallas/banner',
  banner_marched: 'murallas/march',
  banner_rose: 'murallas/promote',
  banner_lost: 'murallas/banner',
  edict_proclaimed: 'murallas/action-card',
  edict_opened: 'murallas/action-card',
  cards_taken: 'hand',
  raid_moved: 'murallas/raid',
  raid_attacked: 'murallas/raid',
  laurel_won: 'murallas/laurel',
  city_ruined: 'murallas/ruin',
  campaign_started: 'murallas/raid',
  raid_ended: 'murallas/raid',
}

/** On the last day the attack speaks, and what it does to the city comes right after it. */
export function soundOf(event: MurallasEvent): MurallasSound | null {
  switch (event.type) {
    case 'quarter_opened':
      return 'branch'
    case 'landmark_built':
      return 'landmark'
    case 'wall_built':
      return 'wall'
    case 'city_repaired':
      return 'repair'
    case 'banner_recruited':
      return 'recruit'
    case 'banner_marched':
      return 'march'
    case 'banner_rose':
      return 'promote'
    case 'banner_lost':
      return 'displace'
    case 'edict_proclaimed':
      return 'action-play'
    case 'raid_moved':
      return event.day >= RULES.attackDay ? null : 'raid-day'
    case 'raid_attacked':
      return event.held ? 'defence-holds' : 'raid-attack'
    case 'laurel_won':
      return 'laurel'
    case 'city_ruined':
      return 'sack'
    case 'campaign_started':
      return event.target === null ? null : 'muster'
    // The card is heard as it comes, and the new edicts lie open without a sound.
    default:
      return null
  }
}

export function placeOf(event: MurallasEvent): Place | null {
  switch (event.type) {
    case 'good_made':
    case 'quarter_opened':
    case 'landmark_built':
    case 'wall_built':
    case 'city_repaired':
    case 'raid_attacked':
    case 'city_ruined':
      return { at: 'corner', id: event.corner }
    case 'banner_recruited':
    case 'banner_rose':
    case 'banner_lost':
      return { at: 'hex', id: event.hex }
    case 'banner_marched':
      return { at: 'hex', id: event.to }
    case 'campaign_started':
      return event.target === null ? null : { at: 'corner', id: event.target }
    default:
      return null
  }
}

/** Cards from the supply. */
export function cardsOf(event: MurallasEvent): { seat: Seat; card: CardKind }[] {
  if (event.type === 'good_made') return [{ seat: event.seat, card: event.good }]
  if (event.type !== 'cards_taken') return []
  const { seat, cards } = event
  return CARD_KIND_VALUES.flatMap(card =>
    Array.from({ length: cards[card] ?? 0 }, () => ({ seat, card }))
  )
}

/** What the raid did, and whom it goes for next. */
export function isNews(event: MurallasEvent, me: Seat): boolean {
  switch (event.type) {
    case 'raid_attacked':
    case 'raid_ended':
      return true
    case 'laurel_won':
    case 'city_ruined':
      return event.seat === me
    default:
      return false
  }
}

/** Said aloud only when there is time: another event of the same move says what counts. */
const MINOR = new Set<MurallasEvent['type']>([
  'edict_opened',
  'banner_rose',
  'banner_lost',
  'good_made',
])
export const isMinor = ({ type }: MurallasEvent) => MINOR.has(type)
