import { SheetIcon } from '@/features/game/hand/art'
import { t } from '@/i18n/es'
import { GoodButtons } from './GoodButtons'
import type { Expansion } from '../parts'
import { ScenarioChoice } from './ScenarioChoice'

const text = t.mareas

/** Ships and islands (contracts/rules.md, section 19). */
export const mareas: Expansion<'mareas'> = {
  isComplete: false,
  name: text.name,
  about: text.about,
  start: { type: 'mareas', scenario: 'dos_orillas' },
  RoomOptions: ScenarioChoice,
  summary: ({ scenario }) => text.scenarios[scenario].name,
  prompt({ phase }, { names, me }) {
    const own = phase.owed.find(({ seat }) => seat === me)
    return {
      own: text.choose.own(own?.count ?? 0),
      other: text.choose.other(phase.owed.map(({ seat }) => names[seat])),
    }
  },
  sentence({ event }, who) {
    if (event.type === 'ship_built') return text.event.ship_built(who(event.seat))
    return text.event.good_chosen(who(event.seat), event.resource)
  },
  actor: ({ event }) => event.seat,
  EventIcon: ({ event: { event } }) => (
    <SheetIcon name={event.type === 'ship_built' ? 'trade' : 'hand'} />
  ),
  Buttons: GoodButtons,
}
