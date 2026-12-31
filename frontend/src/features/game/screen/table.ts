/** What the parts of the game screen share. Nothing here decides a rule. */
import type { Dice, LegalMoves, Move, SeatView, View } from '@/lib/engine/contract'
import { partsOf } from '@/features/expansions/registry'
import type { LegalLookup } from '@/lib/engine/legal-lookup'

/** What a part of the screen needs to let the player act. */
export interface Play {
  view: SeatView
  /**
   * What the player may do. For a moment after each update it is the last answer, so that nothing
   * flickers; `send` ignores a tap in that moment. Null when the player may do nothing.
   */
  legal: LegalLookup | null
  /** The same as a list, for the panels of hand/ and status/. */
  moves: LegalMoves | null
  /** A move is on its way, or there is no connection: controls wait. */
  busy: boolean
  send: (move: Move) => void
  /** By seat, from `seatNames`. */
  names: string[]
}

/**
 * The list behind the lookups. `useLegalMoves` gives only the lookups; when it also gives the list,
 * this can go.
 */
export function movesOf(legal: LegalLookup): LegalMoves {
  const one = (can: boolean, move: Move) => (can ? [move] : [])
  const moves: (Move | null)[] = [
    ...one(legal.canRollFirst, { type: 'roll_first' }),
    ...legal.settlements.values(),
    ...legal.roads.values(),
    ...one(legal.canRollDice, { type: 'roll_dice' }),
    ...one(legal.canPlay.knight, { type: 'play_knight' }),
    ...one(legal.canPlay.road_building, { type: 'play_road_building' }),
    ...legal.yearOfPlenty,
    ...legal.monopoly.values(),
    ...legal.robberHexes.values(),
    ...legal.victims.values(),
    ...legal.cities.values(),
    ...one(legal.canBuyDevelopment, { type: 'buy_development' }),
    ...legal.supplyTrades,
    ...one(legal.canCancelOffer, { type: 'cancel_offer' }),
    ...legal.confirmTrade.values(),
    ...one(legal.canEndTurn, { type: 'end_turn' }),
    legal.acceptTrade,
    legal.declineTrade,
    ...one(legal.canWithdrawProposal, { type: 'withdraw_proposal' }),
    ...legal.expansion,
  ]
  return {
    seat: legal.seat,
    moves: moves.filter(move => move !== null),
    limit: legal.discard ?? legal.offerTrade ?? legal.proposeTrade,
    default: legal.defaultMove,
  }
}

/** Without the rules engine the player can still roll and end the turn: the server judges it. */
export function movesWithoutRules({ seat, public: { phase, must_act } }: SeatView): LegalMoves {
  const type =
    phase.type === 'first_player'
      ? 'roll_first'
      : phase.type === 'roll'
        ? 'roll_dice'
        : phase.type === 'main' ||
            (phase.type === 'expansion' && partsOf(phase.phase).mayEndTurn?.(phase.phase))
          ? 'end_turn'
          : null
  return {
    seat,
    moves: type && must_act.includes(seat) ? [{ type }] : [],
    limit: null,
    default: null,
  }
}

/** The dice on the table: the last roll of this turn, or the viewer's own for the first turn. */
export function diceOf(view: View): Dice | undefined {
  const { phase } = view.public
  if (phase.type === 'first_player') {
    const own = view.type === 'seat' && phase.round.find(({ seat }) => seat === view.seat)
    return (own && own.dice) || undefined
  }
  if ('dice' in phase) return phase.dice
  if (phase.type === 'expansion' && 'phase' in phase.phase) {
    const asked = phase.phase.phase
    // What the expansion asks for after the roll.
    if ('dice' in asked) return asked.dice
    if ('resume' in asked && asked.resume.type === 'main') return asked.resume.dice
  }
  if ('resume' in phase && phase.resume.type === 'main') return phase.resume.dice
  return undefined
}
