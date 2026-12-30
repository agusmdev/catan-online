import {
  BOARD,
  PLAYABLE_CARD_VALUES,
  type LegalMoves,
  type Move,
  type MovePlayMonopoly,
  type MovePlayYearOfPlenty,
  type PlayableCard,
  type ResourceCounts,
  type SeatView,
} from '@/lib/engine/contract'
import { t } from '@/i18n/es'
import { mapResources, totalOf } from './resources'

/**
 * What the hand panels show. Whether something is possible comes only from
 * `LegalMoves`; the rest here explains to the player why it is not.
 */

export const BUY_ITEMS = ['road', 'settlement', 'city', 'development'] as const
export type BuyItem = (typeof BUY_ITEMS)[number]
/** These need a place on the board, so buying one starts with choosing it. */
export type PlacedItem = Exclude<BuyItem, 'development'>

const BUY_MOVE = {
  road: 'build_road',
  settlement: 'build_settlement',
  city: 'build_city',
  development: 'buy_development',
} as const satisfies Record<BuyItem, Move['type']>

export interface BuyOption {
  item: BuyItem
  possible: boolean
  cost: ResourceCounts
  /** Cards of the cost that the player lacks. */
  missing: ResourceCounts
  /** Pieces, or cards in the deck. */
  left: number
  /** Why it is not possible, when that is about this item and not about the moment. */
  reason: string | null
}

const allows = (legal: LegalMoves | null, type: Move['type']) =>
  legal?.moves.some(move => move.type === type) ?? false

/** Why nothing can be bought now, or null in the player's own action phase. */
export function buyingBlocked({ seat, public: { phase } }: SeatView): string | null {
  const { notNow } = t.hand.buy
  switch (phase.type) {
    case 'first_player':
      return notNow.first
    case 'setup_settlement':
    case 'setup_road':
      return notNow.setup
    case 'finished':
      return notNow.finished
    default:
      if (phase.turn.active !== seat) return notNow.waiting
      if (phase.type === 'main') return null
      return phase.type === 'roll' ? notNow.roll : notNow.pending
  }
}

export function buyOptions(view: SeatView, legal: LegalMoves | null): BuyOption[] {
  const me = view.public.players[view.seat]
  const left: Record<BuyItem, number> = {
    road: me.roads_left,
    settlement: me.settlements_left,
    city: me.cities_left,
    development: view.public.deck_cards,
  }
  const isMoment = legal !== null && buyingBlocked(view) === null

  return BUY_ITEMS.map(item => {
    const cost = BOARD.costs[item]
    const missing = mapResources(resource =>
      Math.max(0, cost[resource] - view.own.resources[resource])
    )
    const possible = allows(legal, BUY_MOVE[item])
    const reason = () => {
      if (possible) return null
      if (left[item] === 0) return t.hand.buy.noneLeft(item)
      if (totalOf(missing) > 0) return t.hand.buy.missing(missing)
      return isMoment && item !== 'development' ? t.hand.buy.noPlace(item) : null
    }
    return { item, possible, cost, missing, left: left[item], reason: reason() }
  })
}

export interface HeldCard {
  card: PlayableCard
  /** All the copies. */
  count: number
  /** Those bought this turn. */
  bought: number
  playable: boolean
  /** Why it cannot be played now. */
  reason: string | null
}

const PLAY_MOVE = {
  knight: 'play_knight',
  road_building: 'play_road_building',
  year_of_plenty: 'play_year_of_plenty',
  monopoly: 'play_monopoly',
} as const satisfies Record<PlayableCard, Move['type']>

export const canPlay = (legal: LegalMoves | null, card: PlayableCard) =>
  allows(legal, PLAY_MOVE[card])

function blockedReason({ seat, own, public: { phase } }: SeatView, card: PlayableCard) {
  const { blocked } = t.hand.development
  if (phase.type === 'finished') return blocked.finished
  if (!('turn' in phase) || phase.turn.active !== seat) return blocked.waiting
  if (own.development[card] === 0) return blocked.bought
  return phase.turn.development_played ? blocked.played : blocked.pending
}

/** The kinds of card the player holds and could play one day. */
export function heldCards(view: SeatView, legal: LegalMoves | null): HeldCard[] {
  const { development, development_new: bought } = view.own
  return PLAYABLE_CARD_VALUES.filter(card => development[card] + bought[card] > 0).map(card => {
    const playable = canPlay(legal, card)
    return {
      card,
      count: development[card] + bought[card],
      bought: bought[card],
      playable,
      reason: playable ? null : blockedReason(view, card),
    }
  })
}

export const victoryCards = ({ own }: SeatView) =>
  own.development.victory_point + own.development_new.victory_point

export const inventionMoves = (legal: LegalMoves | null) =>
  (legal?.moves ?? []).filter(
    (move): move is MovePlayYearOfPlenty => move.type === 'play_year_of_plenty'
  )

export const monopolyMoves = (legal: LegalMoves | null) =>
  (legal?.moves ?? []).filter((move): move is MovePlayMonopoly => move.type === 'play_monopoly')
