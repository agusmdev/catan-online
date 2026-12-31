import type { Move, VoyagesMove } from '@/lib/engine/contract'

export const send = (move: VoyagesMove): Move => ({
  type: 'expansion',
  move: { type: 'voyages', move },
})

/** The legal moves of this expansion, without what wraps them. */
export const movesIn = (moves: readonly Move[]): VoyagesMove[] =>
  moves.flatMap(move =>
    move.type === 'expansion' && move.move.type === 'voyages' ? [move.move.move] : []
  )
