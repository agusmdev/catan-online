import { SheetIcon } from '@/features/game/hand/art'
import { t } from '@/i18n/es'
import type { IconName } from '@/lib/art'
import type { MurallasEvent, MurallasSecret } from '@/lib/engine/contract'
import type { Expansion } from '../parts'

const text = t.murallas
type Happening = (MurallasEvent | MurallasSecret)['type']

const ICONS: Record<Happening, IconName> = {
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

/**
 * Cities and their defence (contracts/murallas.md). The engine does not play it yet, so a game stops
 * at its first roll. Here is what the log and the prompts say; the board and the panels are to do.
 */
export const murallas: Expansion<'murallas'> = {
  isComplete: false,
  name: text.name,
  about: text.about,
  start: { type: 'murallas' },
  // It has no options.
  RoomOptions: () => null,
  summary: () => text.summary,
  prompt({ phase }, { names }) {
    if (phase.type === 'sack')
      return { own: text.sack.own, other: text.sack.other(phase.pending.map(seat => names[seat])) }
    return { own: text.retreat.own, other: text.retreat.other(names[phase.seat]) }
  },
  sentence({ event }, who) {
    const say = text.event
    switch (event.type) {
      case 'event_rolled':
        return say.event_rolled(event.face)
      case 'raid_moved':
        return say.raid_moved(event.day)
      case 'raid_attacked': {
        const defence = event.shares.reduce((sum, share) => sum + share, 0)
        return say.raid_attacked(event.strength, defence, event.held)
      }
      case 'cards_taken':
        return say.cards_taken(who(event.seat), event.cards)
      case 'action_drawn':
      case 'action_sold':
        return say[event.type](who(event.seat), text.actions[event.card])
      case 'action_drawn_hidden':
      case 'action_sold_hidden':
        return say[event.type](who(event.seat), event.branch)
      case 'action_played':
        return say.action_played(who(event.seat), text.actions[event.action.type])
      case 'branch_raised':
        return say.branch_raised(who(event.seat), event.branch, event.level)
      case 'landmark_taken':
        return say.landmark_taken(who(event.seat), text.landmarks[event.branch])
      case 'banner_promoted':
        return say.banner_promoted(who(event.seat), event.rank)
      case 'bartered': {
        const { seat, victim, get, give, count } = event
        return say.bartered(who(seat), who(victim), { [get]: count }, { [give]: count }, get)
      }
      default:
        return say[event.type](who(event.seat))
    }
  },
  actor: ({ event }) => ('seat' in event ? event.seat : null),
  EventIcon: ({ event: { event } }) => <SheetIcon name={ICONS[event.type]} />,
}
