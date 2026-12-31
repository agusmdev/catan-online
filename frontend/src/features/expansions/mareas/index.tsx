import { GameIcon } from '@/components/GameIcon'
import { SheetIcon } from '@/features/game/hand/art'
import { t } from '@/i18n/es'
import { Guide } from './Guide'
import { PhaseButtons } from './PhaseButtons'
import type { Expansion } from '../parts'
import { pieces } from './pieces'
import { ScenarioChoice } from './ScenarioChoice'
import { ShipIcon } from './ShipIcon'
import { Water } from './Ships'
import { SeatNote } from './SeatNote'
import { StrikeButton } from './StrikeButton'
import { Ground } from './Ground'

const text = t.mareas

/** Ships and islands (contracts/mareas.md). */
export const mareas: Expansion<'mareas'> = {
  isComplete: false,
  name: text.name,
  about: text.about,
  start: { type: 'mareas', scenario: 'dos_orillas' },
  RoomOptions: ScenarioChoice,
  summary: ({ scenario }) => text.scenarios[scenario].name,
  prompt({ phase }, { view, names, me }) {
    if (phase.type === 'steal_at_sea') {
      return {
        own: text.steal.own(phase.targets.map(seat => names[seat])),
        other: text.steal.other(view.must_act.map(seat => names[seat])[0]),
      }
    }
    const own = phase.owed.find(({ seat }) => seat === me)
    return {
      own: text.choose.own(own?.count ?? 0),
      other: text.choose.other(phase.owed.map(({ seat }) => names[seat])),
    }
  },
  sentence({ event }, who) {
    const say = text.event
    switch (event.type) {
      case 'ship_built':
        return say.ship_built[event.source](who(event.seat))
      case 'good_chosen':
        return say.good_chosen(who(event.seat), event.resource)
      case 'fog_lifted': {
        const { content } = event
        // Fog never hides fog.
        const what =
          content.type === 'land' ? content : content.type === 'fog' ? 'sea' : content.type
        return say.fog_lifted(who(event.seat), what, event.card)
      }
      case 'lair_struck':
        return say.lair_struck(who(event.seat), event.left)
      case 'lair_fallen':
        return say.lair_fallen(event.seat === null ? null : who(event.seat))
      default:
        return say[event.type](who(event.seat))
    }
  },
  actor: ({ event }) => event.seat,
  EventIcon({ event: { event } }) {
    switch (event.type) {
      case 'ship_built':
      case 'ship_moved':
        return <ShipIcon className="size-5" />
      case 'good_chosen':
      case 'fog_lifted':
        return <SheetIcon name="hand" />
      case 'corsair_moved':
        return <SheetIcon name="robber" />
      default:
        return <GameIcon name="flag" />
    }
  },
  Guide,
  Buttons: PhaseButtons,
  MainButtons: StrikeButton,
  SeatNote,
  art: 'mareas',
  page: ({ hexes }) =>
    hexes.length === 58 ? 'board/page-mareas-large' : 'board/page-mareas-small',
  Ground,
  Layer: Water,
  Layer3D: { files: ['mareas', 'mareas_sea'], load: async () => (await import('./Scene3D')).scene },
  pieces,
}
