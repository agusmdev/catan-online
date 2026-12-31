import { lazy } from 'react'
import { SheetIcon } from '@/features/game/hand/art'
import { t } from '@/i18n/es'
import type { MurallasRank } from '@/lib/engine/contract'
import type { Expansion } from '../parts'
import { ownCards } from './Actions'
import { Branches } from './Branches'
import { describe } from './describe'
import { cardsOf, ICONS, isMinor, placeOf, soundOf } from './events'
import { cardParts, murallasOf } from './facts'
import { flat } from './flat'
import { pieces } from './pieces'
import { SeatNote } from './SeatNote'
import { DIE_FRAMES, faceSprite } from './signs'
import { pack } from './sounds'

const text = t.murallas
/** Only its games and its rooms download them. */
const Status = lazy(async () => ({ default: (await import('./Raid')).Status }))
const Guide = lazy(async () => ({ default: (await import('./Guide')).Guide }))

/**
 * Cities and their defence (contracts/murallas.md). The engine does not play it yet, so a game stops
 * at its first roll: the screens are at /dev/murallas. The 3D board is to do.
 */
export const murallas: Expansion<'murallas'> = {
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
  setupPrompt(phase, names) {
    if (phase.round !== 1) return null
    const { own, other } = phase.type === 'setup_settlement' ? text.setup.city : text.setup.road
    return { own, other: other(names[phase.active]) }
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
        return say.landmark_taken(
          who(event.seat),
          text.landmarks[event.branch],
          event.previous === null ? null : who(event.previous)
        )
      case 'banner_promoted':
        return say.banner_promoted(who(event.seat), event.rank as Extract<MurallasRank, 1 | 2 | 3>)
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
  Shop: Branches,
  ownCards,
  cards: cardParts(text.branch.rate),
  isSpared: (view, seat) => !!murallasOf(view)?.safe.includes(seat),
  dieOf({ event }) {
    if (event.type !== 'event_rolled') return null
    const name = text.die.shows(text.die.face[event.face])
    return { sprite: faceSprite(event.face), frames: DIE_FRAMES, name }
  },
  SeatNote,
  Status,
  Guide,
  RoomGuide: Guide,
  flat,
  pieces,
  describe,
  placeOf: ({ event }) => placeOf(event),
  cardsOf: ({ event }) => cardsOf(event),
  isMinor: ({ event }) => isMinor(event),
  sound: { pack, of: ({ event }) => soundOf(event) },
}
