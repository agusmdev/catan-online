import { SheetIcon } from '@/features/game/hand/art'
import type { Expansion } from '../parts'
import { Cities } from './Cities'
import { describe } from './describe'
import { Edicts, EdictsSign } from './Edicts'
import { cardsOf, ICONS, isMinor, placeOf, soundOf } from './events'
import { cardParts } from './facts'
import { flat, Layer } from './flat'
import { Guide, RoomGuide } from './Guide'
import { newsOf } from './news'
import { pieces } from './pieces'
import { resultOf, SeatNote } from './SeatNote'
import { Status } from './Siege'
import { Medal } from './signs'
import { pack } from './sounds'
import { words } from './texts'

const say = words.event

/** Cities that grow, and the raid that comes for one of them (contracts/murallas.md). */
export const murallas: Expansion<'murallas'> = {
  name: words.name,
  about: words.about,
  start: { type: 'murallas' },
  // It has no options.
  RoomOptions: () => null,
  summary: () => words.summary,
  // It has no phase of its own (O-MTIME-1).
  prompt: (phase: never) => phase,
  sentence({ event }, who, { view }) {
    switch (event.type) {
      case 'good_made':
        return say.good_made(who(event.seat), event.good)
      case 'quarter_opened':
      case 'landmark_built':
        return say[event.type](who(event.seat), event.quarter)
      case 'banner_recruited':
      case 'banner_rose':
        return say[event.type](who(event.seat), event.rank)
      case 'edict_proclaimed':
        return say.edict_proclaimed(who(event.seat), event.edict.type)
      case 'edict_opened':
        return say.edict_opened(event.card)
      case 'cards_taken':
        return say.cards_taken(who(event.seat), event.cards)
      case 'raid_moved':
        return say.raid_moved(event.origin, event.day)
      case 'raid_attacked':
        return say.raid_attacked(who(event.seat), event.strength, event.defence, event.held)
      case 'campaign_started': {
        const owner = event.target === null ? null : view?.buildings[event.target]?.seat
        return say.campaign_started(event.campaign, owner == null ? null : who(owner))
      }
      case 'raid_ended':
        return say.raid_ended(event.points_to_win)
      default:
        return say[event.type](who(event.seat))
    }
  },
  actor: ({ event }) => ('seat' in event ? event.seat : null),
  EventIcon: ({ event: { event } }) => <SheetIcon name={ICONS[event.type]} />,
  panels: [
    {
      name: 'cities',
      title: words.cities.title,
      Panel: Cities,
      button: {
        label: words.cities.button,
        icon: ({ className }) => <Medal name="works" className={className} />,
      },
    },
    { name: 'edicts', title: words.board.title, Panel: Edicts, Sign: EdictsSign },
  ],
  cards: cardParts(words.rate),
  SeatNote,
  Status,
  Guide,
  RoomGuide,
  Layer,
  flat,
  Layer3D: { files: ['murallas'], load: async () => (await import('./Scene3D')).scene },
  pieces,
  describe,
  placeOf: ({ event }) => placeOf(event),
  cardsOf: ({ event }) => cardsOf(event),
  newsOf: (events, me, who, view) =>
    newsOf(
      events.map(({ event }) => event),
      me,
      who,
      view
    ),
  resultOf,
  isMinor: ({ event }) => isMinor(event),
  sound: { pack, of: ({ event }) => soundOf(event) },
}
