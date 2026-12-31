import { rowOf } from '@/features/board/names'
import { t } from '@/i18n/es'
import type { Expansion } from '../parts'
import { describe } from './describe'
import { isMinor, placeOf, SIGN, soundOf } from './events'
import { flat, Layer } from './flat'
import { Guide, RoomGuide } from './Guide'
import { pieces } from './pieces'
import { ScenarioChoice } from './ScenarioChoice'
import { SeatNote } from './SeatNote'
import { Sign } from './signs'
import { pack } from './sounds'

const text = t.mareas

/** Ships and islands (contracts/mareas.md). */
export const mareas: Expansion<'mareas'> = {
  name: text.name,
  about: text.about,
  start: { type: 'mareas', scenario: 'dos_orillas' },
  RoomOptions: ScenarioChoice,
  summary: ({ scenario }) => text.scenarios[scenario].name,
  prompt: (_, { view, names }) => ({
    own: text.pieces.capture.ask,
    other: text.capture(view.must_act.map(seat => names[seat])[0]),
  }),
  sentence({ event }, who, { view }) {
    const say = text.event
    switch (event.type) {
      case 'ship_built':
        return say.ship_built[event.source](who(event.seat))
      case 'corsair_moved':
        return say.corsair_moved(who(event.seat), view ? rowOf(view.board, event.hex) : null)
      case 'ship_captured':
        return say.ship_captured(who(event.seat), who(event.victim))
      case 'flag_won':
        return say.flag_won(who(event.seat), event.previous === null ? null : who(event.previous))
      case 'fog_lifted': {
        const { content } = event
        // Fog hides land, deserts, fairs and sea.
        const what =
          content.type === 'land'
            ? content
            : content.type === 'desert' || content.type === 'fair'
              ? content.type
              : 'sea'
        return say.fog_lifted(who(event.seat), what)
      }
      case 'crag_rammed':
        return say.crag_rammed(who(event.seat), event.left)
      case 'crag_fallen':
        return say.crag_fallen(event.seat === null ? null : who(event.seat))
      default:
        return say[event.type](who(event.seat))
    }
  },
  actor: ({ event }) => event.seat,
  EventIcon: ({ event: { event } }) => <Sign name={SIGN[event.type]} />,
  Guide,
  RoomGuide,
  SeatNote,
  Layer,
  flat,
  describe,
  placeOf: ({ event }, view) => placeOf(event, view),
  isMinor: ({ event }) => isMinor(event),
  sound: { pack, of: ({ event }) => soundOf(event) },
  Layer3D: { files: ['mareas', 'mareas_sea'], load: async () => (await import('./Scene3D')).scene },
  pieces,
}
