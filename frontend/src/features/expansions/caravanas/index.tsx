import { lazy } from 'react'
import { t } from '@/i18n/es'
import type { Expansion } from '../parts'
import { MainButtons } from './Deals'
import { describe } from './describe'
import { cardsOf, ICON, isMinor, placeOf, soundOf } from './events'
import { flat, Layer } from './flat'
import { Guide, RoomGuide } from './Guide'
import { pieces } from './pieces'
import { PhaseButtons } from './PhaseButtons'
import { RoomOptions } from './RoomOptions'
import { caravanasOf, trails, VARIANTS } from './rules'
import { SeatNote } from './SeatNote'
import { actor, sentence } from './sentence'
import { Shop } from './Shop'
import { chroniclePicture, Sign } from './signs'
import { pack } from './sounds'

const text = t.caravanas
/** Only its games download them. */
const Status = lazy(async () => ({ default: (await import('./panels')).Status }))
const Bid = lazy(async () => ({ default: (await import('./panels')).Bid }))

/** Trade, transport and the border (contracts/caravanas.md). */
export const caravanas: Expansion<'caravanas'> = {
  name: text.name,
  about: text.about,
  start: {
    type: 'caravanas',
    scenario: 'fair',
    variants: { chronicles: false, gentle_robber: false, harbour_guild: false },
  },
  RoomOptions,
  players: ({ scenario }) => (scenario === 'duel' ? [2] : [3, 4, 5, 6]),
  summary: ({ scenario, variants }) =>
    text.summary(
      text.scenarios[scenario].name,
      VARIANTS.filter(variant => variants[variant]).map(variant => text.variants[variant].name)
    ),
  prompt({ phase }, { names, me, view }) {
    const prompt = text.prompt
    switch (phase.type) {
      case 'bid': {
        const waiting = phase.bids.filter(({ placed }) => !placed).map(({ seat }) => seat)
        return {
          own: me !== null && !waiting.includes(me) ? prompt.bid.waiting : prompt.bid.own,
          other: prompt.bid.other(waiting.map(seat => names[seat])),
        }
      }
      case 'march':
        return { own: prompt.march.own(phase.steps), other: prompt.march.other(names[phase.guide]) }
      case 'gift': {
        const own = phase.owed.find(({ seat }) => seat === me)
        return {
          own: prompt.gift.own(own?.count ?? 0),
          other: prompt.gift.other(phase.owed.map(({ seat }) => names[seat])),
        }
      }
      case 'settlers':
        return { own: prompt.settlers.own, other: prompt.settlers.other(names[view.must_act[0]]) }
    }
  },
  sentence: ({ event }, who, told) => sentence(event, who, told),
  actor: ({ event }) => actor(event),
  EventIcon: ({ event: { event } }) => <Sign name={ICON[event.type]} />,
  Buttons: PhaseButtons,
  Guide,
  RoomGuide,
  isSafeFromRobber: (view, seat) =>
    !!caravanasOf(view)?.variants.gentle_robber && trails(view, seat),
  // Neither is legal twice for the same question: the server refuses it (CF-LAN-2, CF-GIFT-1).
  hasOwnTerms: ({ move }) => move.type === 'place_bid' || move.type === 'take_gift',
  MainButtons,
  Shop,
  SeatNote,
  Status,
  Task: {
    title: ({ phase }) => (phase.type === 'bid' ? text.bid.title : null),
    Panel: Bid,
  },
  Layer,
  Layer3D: { files: ['caravanas'], load: async () => (await import('./Scene3D')).scene },
  pieces,
  flat,
  describe,
  placeOf: ({ event }) => placeOf(event),
  cardsOf: ({ event }) => cardsOf(event),
  drawnOf: ({ event }) =>
    event.type === 'chronicle_drawn' ? chroniclePicture(event.event ?? 'quiet') : null,
  isMinor: ({ event }) => isMinor(event),
  sound: { pack, of: ({ event }) => soundOf(event) },
}
