import {
  PLAYABLE_CARD_VALUES,
  type LegalMoves,
  type Move,
  type MovePlayMonopoly,
  type MovePlayYearOfPlenty,
  type PlayableCard,
  type ResourceCounts,
  type SeatView,
} from '@/lib/engine/contract'
import type { ExpansionPiece } from '@/features/board/aim'
import type { PieceOffer } from '@/features/expansions/parts'
import { t } from '@/i18n/es'
import { hasBaseExtras, hasDevelopments } from '@/features/expansions/registry'
import { offersOf, textOf } from '../placing/expansion'
import { costOf } from './kinds'
import { missingFrom, totalOf } from './resources'

/**
 * What the hand panels show. Whether something is possible comes only from
 * `LegalMoves`; the rest here explains to the player why it is not.
 */

export const BUY_ITEMS = ['road', 'settlement', 'city', 'development'] as const
export type BuyItem = (typeof BUY_ITEMS)[number]
/** These need a place on the board, so buying one starts with choosing it. */
export type PlacedItem = Exclude<BuyItem, 'development'> | ExpansionPiece

const BUY_MOVE = {
  road: 'build_road',
  settlement: 'build_settlement',
  city: 'build_city',
  development: 'buy_development',
} as const satisfies Record<BuyItem, Move['type']>

export type BuyOption = BuyFacts &
  ({ item: BuyItem; icon: null } | { item: ExpansionPiece; icon: PieceOffer['icon'] })

interface BuyFacts {
  name: string
  /** The button, and its whole name for screen readers. */
  action: string
  actionName: string
  /** How many are left, or null when there is nothing to say. */
  note: string | null
  possible: boolean
  cost: ResourceCounts
  /** In place of the cards, when it costs something else or nothing. */
  price: string | null
  /** Cards of the cost that the player lacks. */
  missing: ResourceCounts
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

  const text = t.hand.buy
  const isCard = (item: BuyOption['item']) => item === 'development'
  const items = BUY_ITEMS.filter(item =>
    isCard(item) ? hasDevelopments(view.public) : item !== 'city' || hasBaseExtras(view.public)
  )
  const base = items.map((item): BuyOption => {
    const cost = costOf(view, item)
    const missing = missingFrom(view.own.resources, cost)
    const possible = allows(legal, BUY_MOVE[item])
    const reason = () => {
      if (possible) return null
      if (left[item] === 0) return t.hand.buy.noneLeft(item)
      if (totalOf(missing) > 0) return t.hand.buy.missing(missing)
      return isMoment && item !== 'development' ? t.hand.buy.noPlace(item) : null
    }
    return {
      item,
      icon: null,
      name: text.item(item),
      action: text.action[item],
      actionName: text.actionNamed(item),
      note: left[item] > 0 ? text.left(item, left[item]) : null,
      possible,
      cost,
      price: null,
      missing,
      reason: reason(),
    }
  })
  const moves = (legal?.moves ?? []).filter(move => move.type === 'expansion')
  const own = offersOf(view, moves).map(({ piece, left: amount, ...offer }): BuyOption => {
    const { confirm } = textOf(view.public, piece)
    const isKnown = !offer.possible && (isMoment || amount === 0 || totalOf(offer.missing) > 0)
    return {
      ...offer,
      item: piece,
      action: confirm,
      actionName: text.offerNamed(confirm, offer.name),
      note: amount ? text.leftOfIt(amount) : null,
      reason: isKnown ? offer.reason : null,
    }
  })
  // The cards come last, after everything that goes on the board.
  return [
    ...base.filter(({ item }) => !isCard(item)),
    ...own,
    ...base.filter(({ item }) => isCard(item)),
  ]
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
