import type {
  Corner,
  Edge,
  Hex,
  LegalMoves,
  LimitDiscard,
  LimitOfferTrade,
  LimitProposeTrade,
  Move,
  PlayableCard,
  Resource,
  Seat,
} from './contract'

type MoveOf<Type extends Move['type']> = Extract<Move, { type: Type }>

/**
 * The legal moves, arranged for the board and the panels. Each lookup gives the move to send, so a
 * tap is `send(legal.roads.get(edge))`. What is missing is not legal now.
 */
export interface LegalLookup {
  seat: Seat
  /** Corners that take a settlement, in the placement rounds or bought. */
  settlements: ReadonlyMap<Corner, MoveOf<'place_settlement' | 'build_settlement'>>
  /** Edges that take a road: in the placement rounds, free or bought. */
  roads: ReadonlyMap<Edge, MoveOf<'place_road' | 'build_road'>>
  /** Own settlements that can become a city. */
  cities: ReadonlyMap<Corner, MoveOf<'build_city'>>
  /** Where the robber may go. */
  robberHexes: ReadonlyMap<Hex, MoveOf<'move_robber'>>
  /** Whom to steal from. */
  victims: ReadonlyMap<Seat, MoveOf<'steal'>>
  canRollFirst: boolean
  canRollDice: boolean
  canEndTurn: boolean
  canBuyDevelopment: boolean
  /** Which development cards can be played now. */
  canPlay: Readonly<Record<PlayableCard, boolean>>
  /** The sets of cards that Year of Plenty may take. */
  yearOfPlenty: readonly MoveOf<'play_year_of_plenty'>[]
  /** Trades with the supply, all rates. */
  supplyTrades: readonly MoveOf<'trade_supply'>[]
  /** The active player: opponents whose open terms can be confirmed. */
  confirmTrade: ReadonlyMap<Seat, MoveOf<'confirm_trade'>>
  canCancelOffer: boolean
  /** An opponent: the answers to the open offer. */
  acceptTrade: MoveOf<'accept_trade'> | null
  declineTrade: MoveOf<'decline_trade'> | null
  canWithdrawProposal: boolean
  /** Limits, for moves too many to list. Null when the move is not legal. */
  discard: LimitDiscard | null
  offerTrade: LimitOfferTrade | null
  proposeTrade: LimitProposeTrade | null
  /** The move the server sends when time runs out, or null if the game does not wait for this seat. */
  defaultMove: Move | null
  /** Every move of the expansion of this game. */
  expansion: readonly MoveOf<'expansion'>[]
  /** Resources that Monopoly may name. */
  monopoly: ReadonlyMap<Resource, MoveOf<'play_monopoly'>>
}

export function lookUp({ seat, moves, limit, default: defaultMove }: LegalMoves): LegalLookup {
  const all = <Type extends Move['type']>(...types: Type[]) =>
    moves.filter((move): move is MoveOf<Type> => (types as string[]).includes(move.type))
  const by = <Key, Item>(items: Item[], key: (item: Item) => Key) =>
    new Map(items.map(item => [key(item), item]))
  const can = (type: Move['type']) => moves.some(move => move.type === type)

  return {
    seat,
    settlements: by(all('place_settlement', 'build_settlement'), move => move.corner),
    roads: by(all('place_road', 'build_road'), move => move.edge),
    cities: by(all('build_city'), move => move.corner),
    robberHexes: by(all('move_robber'), move => move.hex),
    victims: by(all('steal'), move => move.seat),
    canRollFirst: can('roll_first'),
    canRollDice: can('roll_dice'),
    canEndTurn: can('end_turn'),
    canBuyDevelopment: can('buy_development'),
    canPlay: {
      knight: can('play_knight'),
      road_building: can('play_road_building'),
      year_of_plenty: can('play_year_of_plenty'),
      monopoly: can('play_monopoly'),
    },
    yearOfPlenty: all('play_year_of_plenty'),
    monopoly: by(all('play_monopoly'), move => move.resource),
    supplyTrades: all('trade_supply'),
    expansion: all('expansion'),
    confirmTrade: by(all('confirm_trade'), move => move.seat),
    canCancelOffer: can('cancel_offer'),
    acceptTrade: all('accept_trade')[0] ?? null,
    declineTrade: all('decline_trade')[0] ?? null,
    canWithdrawProposal: can('withdraw_proposal'),
    discard: limit?.type === 'discard' ? limit : null,
    offerTrade: limit?.type === 'offer_trade' ? limit : null,
    proposeTrade: limit?.type === 'propose_trade' ? limit : null,
    defaultMove,
  }
}
