import { t } from '@/i18n/es'
import { BOARD, type MareasMove, type MoveExpansion } from '@/lib/engine/contract'
import type { ExpansionPieces, MoveOf, PiecePlace } from '../parts'
import { Ghost } from './Ghost'
import { ShipIcon } from './Ships'

const text = t.mareas.pieces
const { ship: cost, ships: all } = BOARD.mareas

/** A ship that moves: first which one, then `ship-to:12`, where the ship of edge 12 goes. */
const STEP = 'ship-to:'

const only = <Type extends MareasMove['type']>(moves: readonly MoveOf<'mareas'>[], type: Type) =>
  moves.flatMap((move): { move: MoveExpansion; inner: Extract<MareasMove, { type: Type }> }[] => {
    const { move: inner } = move.move
    return inner.type === type
      ? [{ move, inner: inner as Extract<MareasMove, { type: Type }> }]
      : []
  })

/** What the player puts on the board: ships, bought or free, a ship that moves, and the corsair. */
export const pieces: ExpansionPieces<'mareas'> = {
  offers: ({ seat, public: { expansion } }) => [
    {
      piece: 'ship',
      name: text.ship.name,
      icon: ShipIcon,
      cost,
      left: all - expansion.ships.filter(owner => owner === seat).length,
    },
    { piece: 'ship-from', name: text['ship-from'].name, icon: ShipIcon, cost: {} },
  ],
  asked: () => null,
  instead: asked => (asked === 'road' ? 'free-ship' : asked === 'robber' ? 'corsair' : null),
  places(piece, moves): PiecePlace[] {
    if (piece === 'ship') {
      return only(moves, 'build_ship').map(({ move, inner }) => ({ at: 'edge', id: inner.edge, move }))
    }
    if (piece === 'free-ship') {
      return only(moves, 'place_ship').map(({ move, inner }) => ({ at: 'edge', id: inner.edge, move }))
    }
    if (piece === 'corsair') {
      return only(moves, 'move_corsair').map(({ move, inner }) => ({ at: 'hex', id: inner.hex, move }))
    }
    const moving = only(moves, 'move_ship')
    if (piece === 'ship-from') {
      const origins = [...new Set(moving.map(({ inner }) => inner.origin))]
      return origins.map(id => ({ at: 'edge', id, next: `${STEP}${id}` }))
    }
    return moving
      .filter(({ inner }) => piece === `${STEP}${inner.origin}`)
      .map(({ move, inner }) => ({ at: 'edge', id: inner.edge, move }))
  },
  text: piece =>
    piece.startsWith(STEP) ? text['ship-to'] : text[piece as Exclude<keyof typeof text, 'ship-to'>],
  Ghost,
}
