import type { PublicView } from '@/lib/engine/contract'

/**
 * Whether this is the second part of a turn of 5 or 6 players, which belongs to the partner: they build,
 * buy and trade with the supply, but not with players (R-BIG-8 to R-BIG-10). The number tells (O-BIG-1).
 */
export const isPartnerPart = ({ players, phase }: Pick<PublicView, 'players' | 'phase'>) =>
  'turn' in phase && isPartnerNumber(players.length, phase.turn.number)

export const isPartnerNumber = (players: number, turn: number) => players > 4 && turn % 2 === 0
