import type { Avatar } from './user'

/** `GameResponse` of backend/app/modules/games/schemas.py. */
export interface Game {
  id: string
  status: 'lobby' | 'running' | 'finished' | 'aborted'
  kind: 'private' | 'ranked'
  board: 'variable' | 'fixed'
  players: 3 | 4
  turn_seconds: number | null
  bots: 'easy' | 'medium' | 'hard' | null
  invite_code: string | null
  host_id: string | null
  seats: GameSeat[]
  seq: number
  /** The seats the game waits for. */
  awaited_seats: number[]
  created_at: string
  started_at: string | null
  finished_at: string | null
  winner_seat: number | null
}

export interface GameSeat {
  seat: number
  /** With no player and no bot level, the player deleted their account. */
  player: { id: string; display_name: string; avatar: Avatar; is_guest: boolean } | null
  bot_level: 'easy' | 'medium' | 'hard' | null
  colour: 'blue' | 'red' | 'orange' | 'white' | null
  ready: boolean
  points: number | null
  place: number | null
  outcome: 'finished' | 'abandoned' | 'replaced_by_bot' | null
  /** They gave up the seat for good, also before the game ends. */
  left: boolean
}

export interface GamesResponse {
  items: Game[]
  total: number
}

/** `LeaveGameResponse` of backend/app/modules/play/schemas.py. */
export interface LeftGame {
  game_id: string
  ranked: boolean
  counts_as_loss: boolean
}
