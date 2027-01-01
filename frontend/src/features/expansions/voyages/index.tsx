import { SheetIcon } from '@/features/game/hand/art'
import type { Who } from '@/i18n/es/status'
import { t } from '@/i18n/es'
import type { IconName } from '@/lib/art'
import type { Seat, VoyagesEvent } from '@/lib/engine/contract'
import type { Expansion } from '../parts'
import { Actions } from './Actions'
import { PhaseButtons } from './PhaseButtons'
import { describe } from './describe'
import { cardsOf, isMinor, placeOf, soundOf } from './events'
import { flat } from './flat'
import { Guide, RoomGuide } from './Guide'
import { Layer } from './Layer'
import { pieces } from './pieces'
import { hasMission, SCENARIOS } from './rules'
import { ScenarioChoice } from './ScenarioChoice'
import { SeatNote } from './SeatNote'
import { Shop } from './Shop'
import { pack } from './sounds'
import { Status } from './Status'

const text = t.voyages

const ICON: Record<VoyagesEvent['type'], IconName> = {
  wharf_built: 'voyages/wharf',
  ship_built: 'voyages/ship',
  loaded: 'voyages/crate',
  thrown_away: 'voyages/crate',
  sailed: 'voyages/ship',
  hex_charted: 'voyages/mission-charts',
  founded: 'voyages/settlers',
  den_stormed: 'voyages/storm',
  crew_landed: 'voyages/crew',
  crate_given: 'voyages/village',
  favour_used: 'voyages/favour',
  bloom_picked: 'voyages/bloom',
  blooms_opened: 'voyages/grove',
  cured: 'voyages/cure',
  raider_moved: 'voyages/raider',
  raider_robbed: 'voyages/hoard',
  hoard_buried: 'voyages/hoard',
  raider_chased: 'voyages/raider',
  fever_came: 'voyages/fever',
}

function sentence(event: VoyagesEvent, who: (seat: Seat) => Who): string {
  const say = text.event
  switch (event.type) {
    case 'loaded':
    case 'thrown_away':
      return say[event.type](who(event.seat), event.cargo)
    case 'hex_charted':
      return say.hex_charted(who(event.seat), event.content)
    case 'den_stormed':
      return say.den_stormed(
        who(event.seat),
        event.loser === null ? null : who(event.loser),
        event.crews
      )
    case 'crate_given':
      return say.crate_given(who(event.seat), event.people, event.wants)
    case 'favour_used':
      return say.favour_used(who(event.seat), event.people, event.cards)
    case 'blooms_opened':
      return say.blooms_opened(event.hexes.length)
    case 'cured':
      return say.cured(who(event.seat), event.steps)
    case 'fever_came':
      return say.fever_came(who(event.seat), event.ended !== null)
    case 'raider_robbed':
      return say.raider_robbed(who(event.seat), event.resource)
    case 'hoard_buried':
      return say.hoard_buried(event.hoard)
    case 'raider_chased':
      return say.raider_chased(who(event.seat), event.hoard)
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
    const { raiders, scenario } =
      view.expansion?.type === 'voyages'
        ? view.expansion.game
        : { raiders: [], scenario: 'first_light' as const }
    const kind =
      raiders.length === 0 ? 'fever' : hasMission(scenario, 'cures') ? 'trouble' : 'raider'
    const { own, other } = text.prompt[kind]
    return { own, other: other(active) }
  },
  setupPrompt(phase, names) {
    const isFirst = phase.round === 1
    const kind =
      phase.type === 'setup_settlement'
        ? isFirst
          ? 'setup_settlement'
          : 'home'
        : isFirst
          ? 'first_road'
          : 'setup_road'
    const { own, other } = text.prompt[kind]
    return { own, other: other(names[phase.active]) }
  },
  sentence: ({ event }, who) => sentence(event, who),
  actor: ({ event }) => ('seat' in event ? event.seat : null),
  EventIcon: ({ event: { event } }) => <SheetIcon name={ICON[event.type]} />,
  Buttons: PhaseButtons,
  hasButtons: ({ phase }) => phase.type === 'raid',
  MainButtons: Actions,
  Shop,
  SeatNote,
  hasBaseExtras: false,
  hasLongestRoad: true,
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
