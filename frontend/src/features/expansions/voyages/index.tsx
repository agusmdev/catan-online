import { SheetIcon } from '@/features/game/hand/art'
import type { Who } from '@/i18n/es/status'
import { t } from '@/i18n/es'
import type { IconName } from '@/lib/art'
import type { Seat, VoyagesEvent } from '@/lib/engine/contract'
import type { Expansion } from '../parts'
import { PhaseButtons } from './PhaseButtons'
import { describe } from './describe'
import { cardsOf, isMinor, placeOf, soundOf } from './events'
import { flat } from './flat'
import { Guide, RoomGuide } from './Guide'
import { Layer } from './Layer'
import { pieces } from './pieces'
import { SCENARIOS } from './rules'
import { ScenarioChoice } from './ScenarioChoice'
import { SeatNote } from './SeatNote'
import { SetSail } from './SetSail'
import { Shop } from './Shop'
import { pack } from './sounds'
import { Status } from './Status'

const text = t.voyages

const ICON: Record<VoyagesEvent['type'], IconName> = {
  wharf_built: 'voyages/wharf',
  ship_built: 'voyages/ship',
  silver_paid: 'voyages/silver',
  card_bought: 'voyages/silver',
  loaded: 'voyages/crate',
  thrown_away: 'voyages/crate',
  sail_set: 'voyages/set-sail',
  sailed: 'voyages/ship',
  hexes_charted: 'voyages/mission-charts',
  wind_bought: 'voyages/fair-wind',
  founded: 'voyages/settlers',
  crew_landed: 'voyages/crew',
  den_fell: 'voyages/den',
  crate_given: 'voyages/village',
  bloom_picked: 'voyages/bloom',
  bloom_delivered: 'voyages/infirmary',
  raider_moved: 'voyages/raider',
  raider_chased: 'voyages/raider',
  banner_taken: 'voyages/banner',
}

function sentence(event: VoyagesEvent, who: (seat: Seat) => Who): string {
  const say = text.event
  switch (event.type) {
    case 'silver_paid':
      return say.silver_paid(event.paid.map(({ seat, silver }) => ({ who: who(seat), silver })))
    case 'card_bought':
      return say.card_bought(who(event.seat), event.resource)
    case 'loaded':
    case 'thrown_away':
      return say[event.type](who(event.seat), event.cargo)
    case 'sailed':
      return say.sailed(who(event.seat), event.toll)
    case 'hexes_charted':
      return say.hexes_charted(
        who(event.seat),
        event.hexes.map(({ content }) => content),
        event.silver
      )
    case 'den_fell':
      return say.den_fell(event.winners.map(({ seat, steps }) => ({ who: who(seat), steps })))
    case 'crate_given':
      return say.crate_given(who(event.seat), event.people, event.befriended)
    case 'raider_chased':
      return say.raider_chased(who(event.seat), event.driven_off)
    case 'banner_taken':
      return say.banner_taken(who(event.seat), event.mission)
    default:
      return say[event.type](who(event.seat))
  }
}

/** Ships that explore an unknown sea (contracts/voyages.md). */
export const voyages: Expansion<'voyages'> = {
  name: text.name,
  about: text.about,
  start: { type: 'voyages', scenario: 'first_light' },
  RoomOptions: ScenarioChoice,
  summary: ({ scenario }) =>
    `${text.scenarios[scenario].name}. ${text.goal(SCENARIOS[scenario].points)}`,
  prompt({ phase }, { view, names, me }) {
    const active = view.phase.type === 'expansion' ? names[view.phase.turn.active] : ''
    if (phase.type === 'raid') {
      const targets = phase.targets.filter(seat => seat !== me).map(seat => names[seat])
      return { own: text.prompt.raid.own(targets), other: text.prompt.raid.other(active) }
    }
    const { own, other } = text.prompt[phase.type]
    return { own, other: other(active) }
  },
  setupPrompt(phase, names) {
    if (phase.round === 2) return null
    const { own, other } = text.prompt[phase.type]
    return { own, other: other(names[phase.active]) }
  },
  sentence: ({ event }, who) => sentence(event, who),
  actor: ({ event }) => (event.type === 'silver_paid' ? null : event.seat),
  EventIcon: ({ event: { event } }) => <SheetIcon name={ICON[event.type]} />,
  mayEndTurn: ({ phase }) => phase.type === 'voyage',
  Buttons: PhaseButtons,
  MainButtons: SetSail,
  Shop,
  SeatNote,
  hasBaseExtras: false,
  pieces,
  Layer,
  flat,
  Status,
  Guide,
  RoomGuide,
  describe,
  placeOf: ({ event }) => placeOf(event),
  cardsOf: ({ event }) => cardsOf(event),
  isMinor: ({ event }) => isMinor(event),
  sound: { pack, of: ({ event }) => soundOf(event) },
  Layer3D: {
    files: ['voyages', 'voyages_sea', 'voyages_shore'],
    hasSea: true,
    load: () => import('./Scene3D').then(module => module.scene),
  },
}
