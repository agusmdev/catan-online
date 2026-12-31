import type { GameEvent, ResourceCounts, Seat, View } from '@/lib/engine/contract'
import type { MoveOrigin } from '@/lib/socket/messages'
import type { Game, GameSeat } from './game'

/** Responses of backend/app/modules/history/schemas.py about one finished game. */

export interface FinishedGame {
  id: string
  kind: Game['kind']
  board: Game['board']
  started_at: string
  finished_at: string
  winner_seat: Seat
  seats: GameSeat[]
}

export interface CardsReceived {
  starting: ResourceCounts
  produced: ResourceCounts
  year_of_plenty: ResourceCounts
  monopoly: ResourceCounts
}

export interface TradeCount {
  count: number
  given: ResourceCounts
  received: ResourceCounts
}

/** Points, not pieces: a city gives 2, and one in ruins 1. */
export interface PointSources {
  settlements: number
  cities: number
  longest_road: number
  largest_army: number
  victory_point_cards: number
  /** Whatever the expansion of the game gave. */
  expansion: number
  total: number
}

/** What a player had at the end of a game with Murallas. What is in a ruin counts only as `ruins`. */
export interface MurallasCounts {
  laurels: number
  landmarks: number
  thriving: number
  ruins: number
}

export interface SeatStatistics {
  seat: Seat
  received: CardsReceived
  /** By the robber. Which card it was stays between the two. */
  stolen: number
  lost_to_theft: number
  lost_to_monopoly: ResourceCounts
  discarded: ResourceCounts
  player_trades: TradeCount
  supply_trades: TradeCount
  points: PointSources
  /** Null in any other game. */
  murallas: MurallasCounts | null
}

/** The points of each seat after move `seq`, until the next entry. Turn 0 is before the first. */
export interface PointsAt {
  seq: number
  turn: number
  points: number[]
}

export interface GameStatistics {
  game: FinishedGame
  duration_seconds: number
  turns: number
  moves: number
  /** From 2 to 12. */
  dice: { total: number; count: number }[]
  points_over_time: PointsAt[]
  seats: SeatStatistics[]
}

/** The game after move `seq`, as this reader saw it. Step 0 is the start, with no events. */
export interface ReplayStep {
  seq: number
  origin: MoveOrigin | null
  events: GameEvent[]
  view: View
}

export interface ReplayPage {
  game_id: string
  rules_version: number
  /** The reader's. Null: they see what a spectator sees. */
  seat: Seat | null
  last_seq: number
  steps: ReplayStep[]
}
