/** Small questions about placing. The rules engine says what may go where: nothing here decides it. */
import type { BoardTarget } from '@/features/board/aim'
import { layoutOf } from '@/features/board/geometry'
import { mapResources, totalOf } from '@/features/game/hand/resources'
import { t } from '@/i18n/es'
import {
  BOARD,
  type Corner,
  type DiscNumber,
  type Move,
  type Resource,
  type SeatView,
  type ViewPhase,
} from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'

export type BuildPiece = 'road' | 'settlement' | 'city'
export type Piece = BuildPiece | 'robber'

/** The places the engine offers for a piece. */
export function targetsFor(legal: LegalLookup, piece: Piece): BoardTarget[] {
  switch (piece) {
    case 'road':
      return [...legal.roads.keys()].map(id => ({ at: 'edge', id, as: 'road' }))
    case 'settlement':
      return [...legal.settlements.keys()].map(id => ({ at: 'corner', id, as: 'settlement' }))
    case 'city':
      return [...legal.cities.keys()].map(id => ({ at: 'corner', id, as: 'city' }))
    case 'robber':
      return [...legal.robberHexes.keys()].map(id => ({ at: 'hex', id, as: 'robber' }))
  }
}

/** The move that puts the piece there, as the engine wrote it. */
export function moveTo(legal: LegalLookup, target: BoardTarget): Move | undefined {
  if (target.as === 'road') return legal.roads.get(target.id)
  if (target.as === 'settlement') return legal.settlements.get(target.id)
  if (target.as === 'city') return legal.cities.get(target.id)
  return legal.robberHexes.get(target.id)
}

/** Where a move puts a piece, or null for any other move. */
export function targetOf(move: Move | null): BoardTarget | null {
  switch (move?.type) {
    case 'place_settlement':
    case 'build_settlement':
      return { at: 'corner', id: move.corner, as: 'settlement' }
    case 'build_city':
      return { at: 'corner', id: move.corner, as: 'city' }
    case 'place_road':
    case 'build_road':
      return { at: 'edge', id: move.edge, as: 'road' }
    case 'move_robber':
      return { at: 'hex', id: move.hex, as: 'robber' }
    default:
      return null
  }
}

/** Whether the piece already stands there. */
export function isOnBoard({ public: { buildings, roads, robber } }: SeatView, target: BoardTarget) {
  if (target.as === 'road') return roads[target.id] !== null
  if (target.as === 'robber') return robber === target.id
  return buildings[target.id]?.piece === target.as
}

/** The piece that the rules ask for in this phase, with no choice, or null. */
export function askedPiece(phase: ViewPhase): Piece | null {
  switch (phase.type) {
    case 'setup_settlement':
      return 'settlement'
    case 'setup_road':
    case 'road_building':
      return 'road'
    case 'move_robber':
      return 'robber'
    default:
      return null
  }
}

/**
 * Changes when the moment in which the player chose is over: another turn, phase or round, or one
 * of their pieces stands on the board. Trades and answers of others do not change it.
 */
export function momentOf({ public: { phase, players, robber }, seat }: SeatView): string {
  const { roads_left, settlements_left, cities_left } = players[seat]
  const turn =
    'turn' in phase
      ? phase.turn.number
      : 'active' in phase
        ? `${phase.round}-${phase.active}`
        : 'start'
  return [phase.type, turn, roads_left, settlements_left, cities_left, robber].join(' ')
}

/** Why a piece cannot be built now, in the words of the buy panel, or null when it can. */
export function whyNot(view: SeatView, legal: LegalLookup, piece: BuildPiece): string | null {
  if (targetsFor(legal, piece).length > 0) return null
  const { roads_left, settlements_left, cities_left } = view.public.players[view.seat]
  const left = { road: roads_left, settlement: settlements_left, city: cities_left }
  const missing = mapResources(resource =>
    Math.max(0, BOARD.costs[piece][resource] - view.own.resources[resource])
  )
  const text = t.hand.buy
  if (left[piece] === 0) return text.noneLeft(piece)
  return totalOf(missing) > 0 ? text.missing(missing) : text.noPlace(piece)
}

export interface Yield {
  resource: Resource
  number: DiscNumber
}

/** What a building on this corner produces, from the hexes it touches. The desert gives nothing. */
export const yieldsOf = ({ public: { board } }: SeatView, corner: Corner): Yield[] =>
  layoutOf(board).map.corners[corner].hexes.flatMap(hex => {
    const content = board.hexes[hex]
    return content.type === 'desert'
      ? []
      : [{ resource: BOARD.terrain_resources[content.terrain], number: content.number }]
  })
