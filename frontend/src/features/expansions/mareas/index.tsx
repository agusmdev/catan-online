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
  Layer: Ships,
  Layer3D: { files: [], load: async () => (await import('./Scene3D')).scene },
  pieces,
}
