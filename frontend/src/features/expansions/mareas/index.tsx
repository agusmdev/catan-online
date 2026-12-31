import { SheetIcon } from '@/features/game/hand/art'
import { t } from '@/i18n/es'
import { GoodButtons } from './GoodButtons'
import type { Expansion, ExpansionPieces } from '../parts'
import { ScenarioChoice } from './ScenarioChoice'
import { ShipGhost, ShipIcon, Ships } from './Ships'

const text = t.mareas

/** Each player has this many, and what one costs (R-MAR-10). */
const SHIPS = 15
const SHIP_COST = { wood: 1, wool: 1 }

const pieces: ExpansionPieces<'mareas'> = {
  offers: ({ seat, public: { expansion } }) => [
    {
      piece: 'ship',
      name: text.ship.name,
      icon: ShipIcon,
      cost: SHIP_COST,
      left: SHIPS - expansion.ships.filter(owner => owner === seat).length,
    },
  ],
  asked: () => null,
  places: (_piece, moves) =>
    moves.flatMap(move => {
      const { move: ship } = move.move
      return ship.type === 'build_ship' ? { at: 'edge', id: ship.edge, move } : []
    }),
  text: () => text.ship,
  Ghost: ShipGhost,
}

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
        // Fog hides land, deserts, fairs and sea.
        const what =
          content.type === 'land'
            ? content
            : content.type === 'desert' || content.type === 'fair'
              ? content.type
              : 'sea'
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
  EventIcon: ({ event: { event } }) => (
    <SheetIcon name={event.type === 'good_chosen' ? 'hand' : 'trade'} />
  ),
  Buttons: GoodButtons,
  Layer: Ships,
  Layer3D: { files: [], load: async () => (await import('./Scene3D')).scene },
  pieces,
}
