/** The shapes of a running game, for the specs: they may import types from here, and nothing from lib/. */
export type {
  Board,
  Building,
  DevelopmentCard,
  GameEvent,
  Move,
  PlayableCard,
  PublicView,
  Resource,
  ResourceCounts,
  Seat,
  SeatView,
  TradeProposal,
  ViewPhase,
} from '@/lib/engine/contract'
export type {
  ClientMove,
  Clocks,
  GamePlayer,
  MoveOrigin,
  ServerMessage,
} from '@/lib/socket/messages'
