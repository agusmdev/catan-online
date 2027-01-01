import { t } from '@/i18n/es'
import { BOARD, type MareasMove, type MoveExpansion } from '@/lib/engine/contract'
import type { ExpansionPieces, MoveOf, PiecePlace } from '../parts'
import { Ghost } from './flat'
import { shipsOf } from './goal'
import { MOVES_TO } from './places'
import { CragSign, ShipSign } from './signs'

const text = t.mareas.pieces
const { ship: cost, ram, ships: all } = BOARD.mareas

const only = <Type extends MareasMove['type']>(moves: readonly MoveOf<'mareas'>[], type: Type) =>
  moves.flatMap((move): { move: MoveExpansion; inner: Extract<MareasMove, { type: Type }> }[] => {
    const { move: inner } = move.move
    return inner.type === type
      ? [{ move, inner: inner as Extract<MareasMove, { type: Type }> }]
      : []
  })

/** What the player puts on the board: ships, bought or free, and the corsair. Or a ship that is there: to move, to capture or to spend. */
export const pieces: ExpansionPieces<'mareas'> = {
  offers: ({ seat, public: { expansion } }) => [
    {
      piece: 'ship',
      name: text.ship.name,
      icon: ShipSign,
      cost,
      left: all - shipsOf(expansion, seat).length,
    },
    {
      piece: 'ship-from',
      name: text['ship-from'].name,
      icon: ShipSign,
      cost: {},
      needs: text['ship-from'].needs,
    },
    ...(expansion.scene.type === 'penon' && expansion.scene.left > 0
      ? [{ piece: 'ram', name: text.ram.name, icon: CragSign, cost: ram, needs: text.ram.needs }]
      : []),
  ],
  asked: () => 'capture',
  instead: asked => (asked === 'road' ? 'free-ship' : asked === 'robber' ? 'corsair' : null),
  places(piece, moves, { public: { expansion, players } }): PiecePlace[] {
    if (piece === 'ship') {
      return only(moves, 'build_ship').map(({ move, inner }) => ({
        at: 'edge',
        id: inner.edge,
        move,
      }))
    }
    if (piece === 'free-ship') {
      return only(moves, 'place_ship').map(({ move, inner }) => ({
        at: 'edge',
        id: inner.edge,
        move,
      }))
    }
    if (piece === 'corsair') {
      return only(moves, 'move_corsair').map(({ move, inner }) => ({
        at: 'hex',
        id: inner.hex,
        move,
      }))
    }
    if (piece === 'capture') {
      return only(moves, 'capture_ship').map(({ move, inner }) => {
        const owner = expansion.ships[inner.edge]
        const colour = owner === null ? null : t.status.player.colour[players[owner].colour]
        const name = colour ? { name: text.capture.ofColour(colour) } : {}
        return { at: 'edge', id: inner.edge, ...name, move }
      })
    }
    if (piece === 'ram') {
      return only(moves, 'ram').map(({ move, inner }) => ({ at: 'edge', id: inner.edge, move }))
    }
    const moving = only(moves, 'move_ship')
    if (piece === 'ship-from') {
      const origins = [...new Set(moving.map(({ inner }) => inner.origin))]
      return origins.map(id => ({ at: 'edge', id, next: `${MOVES_TO}${id}` }))
    }
    return moving
      .filter(({ inner }) => piece === `${MOVES_TO}${inner.origin}`)
      .map(({ move, inner }) => ({ at: 'edge', id: inner.edge, move }))
  },
  text: piece =>
    piece.startsWith(MOVES_TO)
      ? text['ship-to']
      : text[piece as Exclude<keyof typeof text, 'ship-to'>],
  Ghost,
}
