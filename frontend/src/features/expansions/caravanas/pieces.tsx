/** What Caravanas puts on the board, for the common mechanism of features/game/placing. */
import { layoutOf } from '@/features/board/geometry'
import { Sprite } from '@/features/board/Sprite'
import { t } from '@/i18n/es'
import type { SpriteName } from '@/lib/art'
import type { CaravanasMove, Corner, Edge, PublicView } from '@/lib/engine/contract'
import type { ExpansionPieces, MoveOf, PieceOffer, PiecePlace, PieceText } from '../parts'
import { caravanPoint, millPoint, riderPoint, wagonPoint } from './flat'
import { COST, MOST, PRICE } from './rules'
import { Sign, type SignName } from './signs'
import { thingsOf } from './things'

const { act, place: text } = t.caravanas
type Moves = readonly MoveOf<'caravanas'>[]

/** The second step of a ride has the edge of its rider in its name. */
export const FROM = 'ride-from:'

const iconOf = (name: SignName) =>
  function OfferIcon({ className }: { className?: string }) {
    return <Sign name={name} className={className} />
  }
const ICON = {
  bridge: iconOf('bridge'),
  mill: iconOf('mill'),
  rider: iconOf('rider'),
  wagon: iconOf('wagon'),
}

const TEXT: Record<string, PieceText> = {
  bridge: { ask: text.bridge, trial: text.trial.bridge, confirm: text.confirm.build },
  mill: { ask: text.mill, trial: text.trial.mill, confirm: text.confirm.build },
  recruit: { ask: text.recruit, trial: text.trial.recruit, confirm: text.confirm.recruit },
  ride: { ask: text.rideFrom, trial: text.trial.rideTo, confirm: text.confirm.ride },
  drive: { ask: text.drive, trial: text.trial.drive, confirm: text.confirm.drive },
  pave: { ask: text.pave, trial: text.trial.pave, confirm: text.confirm.pave },
  lead: { ask: text.lead, trial: text.trial.lead, confirm: text.confirm.lead },
  settlers: { ask: text.settlers, trial: text.trial.settlers, confirm: text.confirm.settlers },
}
const TO: PieceText = { ...TEXT['ride'], ask: text.rideTo }

/** Where a move goes, as the piece that it is about. */
function placeOf(piece: string, own: CaravanasMove): Pick<PiecePlace, 'at' | 'id'> | null {
  const edge = (id: Edge) => ({ at: 'edge', id }) as const
  const corner = (id: Corner) => ({ at: 'corner', id }) as const
  switch (own.type) {
    case 'build_bridge':
      return piece === 'bridge' ? edge(own.edge) : null
    case 'build_mill':
      return piece === 'mill' ? corner(own.corner) : null
    case 'recruit':
    case 'drive':
    case 'pave':
      return piece === own.type ? edge(own.edge) : null
    case 'ride':
      return piece === FROM + own.origin ? edge(own.target) : null
    case 'lead_caravan':
      return piece === 'lead' ? edge(own.edge) : null
    case 'grow_road':
      return piece === 'settlers' ? edge(own.edge) : null
    case 'grow_settlement':
      return piece === 'settlers' ? corner(own.corner) : null
    default:
      return null
  }
}

function places(piece: string, moves: Moves): PiecePlace[] {
  if (piece === 'ride') {
    const origins = moves.flatMap(({ move: { move } }) =>
      move.type === 'ride' ? [move.origin] : []
    )
    return [...new Set(origins)].map(id => ({ at: 'edge', id, next: FROM + id }))
  }
  return moves.flatMap(move => {
    const at = placeOf(piece, move.move.move)
    return at ? [{ ...at, move }] : []
  })
}

/** The other end of an edge from where something stands. */
export function across(view: PublicView, edge: Edge, from: Corner): Corner {
  const [a, b] = layoutOf(view.board).map.edges[edge].corners
  return a === from ? b : a
}

const Ghost: ExpansionPieces<'caravanas'>['Ghost'] = ({ spot, view, colour, density }) => {
  const { edgeMiddles, edgeRuns, cornerPoints } = layoutOf(view.board)
  const { piece, id, at } = spot
  const things = thingsOf(view)
  const draw = (name: SpriteName, point: { x: number; y: number }) => (
    <Sprite name={name} {...point} density={density} />
  )
  if (piece === 'recruit' || piece.startsWith(FROM))
    return draw(`caravanas/rider-${colour}`, riderPoint(view, id))
  switch (piece) {
    case 'bridge':
      return draw(`caravanas/bridge-${colour}-${edgeRuns[id]}`, edgeMiddles[id])
    case 'mill':
      return draw('caravanas/mill', millPoint(view, id))
    case 'pave':
      return draw(`caravanas/paving-${edgeRuns[id]}`, edgeMiddles[id])
    case 'settlers':
      return at === 'corner'
        ? draw('caravanas/settler-settlement', cornerPoints[id])
        : draw(`caravanas/settler-road-${edgeRuns[id]}`, edgeMiddles[id])
    case 'lead':
      return things.caravan === null
        ? null
        : draw('caravanas/caravan', caravanPoint(view, across(view, id, things.caravan)))
    case 'drive': {
      const seat = view.players.findIndex(player => player.colour === colour)
      const wagon = things.wagons.find(other => other.seat === seat)
      if (!wagon) return null
      const next = across(view, id, wagon.corner)
      const others = things.wagons.filter(({ corner }) => corner === next).length
      return draw(`caravanas/wagon-${colour}`, wagonPoint(view, next, others))
    }
    default:
      return null
  }
}

function offers({
  seat,
  public: view,
}: Parameters<ExpansionPieces<'caravanas'>['offers']>[0]): PieceOffer[] {
  const { table } = view.expansion
  const own = (all: { seat: number }[]) => all.filter(thing => thing.seat === seat).length
  const things = thingsOf(view)
  switch (table.type) {
    case 'river_mills':
      return [
        {
          piece: 'bridge',
          name: act.bridge,
          icon: ICON.bridge,
          cost: COST.bridge,
          left: view.players[seat].roads_left,
          needs: act.needs.bridge,
        },
        {
          piece: 'mill',
          name: act.mill,
          icon: ICON.mill,
          cost: COST.mill,
          left: MOST.mills - own(things.mills),
          needs: act.needs.mill,
        },
      ]
    case 'coast_fires': {
      const riders = own(things.riders)
      return [
        {
          piece: 'recruit',
          name: act.recruit,
          icon: ICON.rider,
          cost: COST.rider,
          left: MOST.riders - riders,
          needs: act.needs.recruit,
        },
        ...(riders > 0
          ? [
              {
                piece: 'ride',
                name: act.ride,
                icon: ICON.rider,
                cost: text.free,
                needs: act.needs.ride,
              },
            ]
          : []),
      ]
    }
    case 'workshops':
      return [
        {
          piece: 'drive',
          name: act.drive,
          icon: ICON.wagon,
          cost: text.strength(table.wagons[seat].strength),
          needs: act.needs.drive,
        },
        {
          piece: 'pave',
          name: act.pave,
          icon: ICON.wagon,
          cost: text.coins(PRICE.pavingCoins),
          needs:
            table.coins[seat] < PRICE.pavingCoins
              ? act.missingCoins(PRICE.pavingCoins - table.coins[seat])
              : act.needs.pave,
        },
      ]
    default:
      return []
  }
}

export const pieces: ExpansionPieces<'caravanas'> = {
  offers,
  asked: ({ phase }) =>
    phase.type === 'march' ? 'lead' : phase.type === 'settlers' ? 'settlers' : null,
  places,
  text(piece, { phase }) {
    if (piece.startsWith(FROM)) return TO
    // Beside a low window this bar is all that the guide reads.
    const march =
      phase.type === 'expansion' && phase.phase.type === 'caravanas' && phase.phase.phase
    if (piece === 'lead' && march && march.type === 'march')
      return { ...TEXT['lead'], ask: text.leadLeft(march.steps) }
    return TEXT[piece]
  },
  Ghost,
}
