import type { CaravanasMove, LegalMoves, Move, MoveExpansion } from '@/lib/engine/contract'

/** The move of Caravanas inside a move, or null for any other. */
export const caravanasMove = (move: Move): CaravanasMove | null =>
  move.type === 'expansion' && move.move.type === 'caravanas' ? move.move.move : null

type Kind = CaravanasMove['type']
type Of<Type extends Kind> = Extract<CaravanasMove, { type: Type }>

export interface Found<Type extends Kind> {
  own: Of<Type>
  /** As the engine wrote it: this is what is sent. */
  move: MoveExpansion
}

/** The legal moves of one kind. */
export function find<Type extends Kind>(legal: LegalMoves | null, type: Type): Found<Type>[] {
  return (legal?.moves ?? []).flatMap(move => {
    const own = caravanasMove(move)
    return own?.type === type ? [{ own: own as Of<Type>, move: move as MoveExpansion }] : []
  })
}
