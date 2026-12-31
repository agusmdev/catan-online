/** What each event of Murallas shows and sounds like, beside its sentence. */
import type { Place } from '@/features/board/geometry'
import type { IconName } from '@/lib/art'
import {
  CARD_KIND_VALUES,
  type CardKind,
  type MurallasEvent,
  type MurallasSecret,
  type Seat,
} from '@/lib/engine/contract'
import type { MurallasSound } from './sounds'

type Happening = MurallasEvent | MurallasSecret

export const ICONS: Record<Happening['type'], IconName> = {
  event_rolled: 'murallas/event-die',
  raid_moved: 'murallas/raid',
  raid_attacked: 'murallas/raid',
  laurel_won: 'murallas/laurel',
  cards_taken: 'hand',
  wall_lost: 'murallas/wall',
  city_ruined: 'murallas/ruin',
  banner_mustered: 'murallas/rally',
  action_drawn: 'murallas/action-card',
  action_drawn_hidden: 'murallas/action-card',
  action_sold: 'murallas/action-card',
  action_sold_hidden: 'murallas/action-card',
  action_played: 'murallas/action-card',
  branch_raised: 'murallas/improve',
  landmark_taken: 'murallas/improve',
  wall_built: 'murallas/wall',
  city_repaired: 'murallas/repair',
  banner_recruited: 'murallas/banner',
  banner_promoted: 'murallas/promote',
  banner_rallied: 'murallas/rally',
  banner_marched: 'murallas/march',
  banner_displaced: 'murallas/march',
  banner_retreated: 'murallas/march',
  banner_dismissed: 'murallas/banner',
  robber_chased: 'robber',
  bartered: 'trade',
  banner_ambushed: 'murallas/banner',
  road_moved: 'murallas/works',
}

/** The kind of thing that happened. A card that only its owner sees sounds as the hidden one. */
export function soundOf(event: Happening): MurallasSound | null {
  switch (event.type) {
    case 'event_rolled':
      return 'event-die'
    case 'raid_moved':
      return event.day >= 6 ? null : 'raid-day'
    case 'raid_attacked':
      return event.held ? 'defence-holds' : 'raid-attack'
    case 'laurel_won':
      return 'laurel'
    case 'wall_lost':
    case 'city_ruined':
      return 'sack'
    case 'banner_mustered':
      return 'muster'
    case 'action_drawn':
    case 'action_drawn_hidden':
      return 'action-draw'
    case 'action_sold':
    case 'action_sold_hidden':
      return 'action-sell'
    case 'action_played':
      return 'action-play'
    case 'branch_raised':
      return 'branch'
    case 'landmark_taken':
      return 'landmark'
    case 'wall_built':
      return 'wall'
    case 'city_repaired':
      return 'repair'
    case 'banner_recruited':
      return 'recruit'
    case 'banner_promoted':
      return 'promote'
    case 'banner_rallied':
      return 'rally'
    case 'banner_marched':
    case 'banner_retreated':
      return 'march'
    case 'banner_displaced':
    case 'banner_ambushed':
      return 'displace'
    case 'road_moved':
      return 'road'
    case 'bartered':
      return event.count > 0 ? 'trade' : null
    default:
      return null
  }
}

export function placeOf(event: MurallasEvent): (Place & { isNew?: boolean }) | null {
  switch (event.type) {
    case 'road_moved':
      return { at: 'edge', id: event.to, isNew: true }
    case 'banner_marched':
    case 'banner_retreated':
      return { at: 'corner', id: event.to }
    case 'wall_lost':
    case 'city_ruined':
    case 'banner_mustered':
    case 'landmark_taken':
    case 'wall_built':
    case 'city_repaired':
    case 'banner_recruited':
    case 'banner_promoted':
    case 'banner_rallied':
    case 'banner_displaced':
    case 'banner_dismissed':
    case 'robber_chased':
    case 'banner_ambushed':
      return { at: 'corner', id: event.corner }
    default:
      return null
  }
}

/** Cards from the supply. Those of a trueque go from hand to hand, and the log says them. */
export function cardsOf(event: MurallasEvent): { seat: Seat; card: CardKind }[] {
  if (event.type !== 'cards_taken') return []
  const { seat, cards } = event
  return CARD_KIND_VALUES.flatMap(card =>
    Array.from({ length: cards[card] ?? 0 }, () => ({ seat, card }))
  )
}

/** What the raid did, and what a player gets or loses without a move of their own. */
export function isNews(event: Happening, me: Seat): boolean {
  switch (event.type) {
    case 'raid_attacked':
      return true
    case 'action_drawn':
    case 'laurel_won':
    case 'wall_lost':
    case 'city_ruined':
    case 'banner_displaced':
    case 'banner_dismissed':
    case 'banner_ambushed':
      return event.seat === me
    case 'bartered':
      return event.victim === me
    default:
      return false
  }
}

/** Said aloud only when there is time: what comes with it, or the raid, says what counts. */
const MINOR = new Set<MurallasEvent['type']>([
  'event_rolled',
  'banner_mustered',
  'action_drawn_hidden',
  'banner_rallied',
])
export const isMinor = ({ type }: MurallasEvent) => MINOR.has(type)
