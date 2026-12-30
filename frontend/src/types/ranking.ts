import type { Game, GameSeat } from './game'

/** `Page[...]` of fastapi-pagination. */
export interface Page<Item> {
  items: Item[]
  total: number
  page: number
  size: number
  pages: number
}

type PublicProfile = NonNullable<GameSeat['player']>

/** `RatingResponse` of backend/app/modules/ratings/schemas.py. No ranked game yet: `rating` is null. */
export interface Rating {
  user_id: string
  rating: number | null
  games_played: number
}

export interface RatingChange {
  before: number
  after: number
}

/** `RatingChangeResponse`: what one ranked game did. */
export interface GameRatingChange extends RatingChange {
  game_id: string
  created_at: string
}

/** People with the same rating share a place: 1, 2, 2, 4. */
export interface LeaderboardEntry {
  place: number
  player: PublicProfile
  rating: number
  games_played: number
  wins: number
}

/** `entry` is null until the player has enough ranked games. */
export interface LeaderboardPlace {
  entry: LeaderboardEntry | null
  games_played: number
  games_needed: number
}

/** `MatchResponse` of backend/app/modules/history/schemas.py. `seat` is that of the person asked for. */
export interface Match {
  game: Pick<Game, 'id' | 'kind' | 'board' | 'seats'> & {
    started_at: string
    finished_at: string
    winner_seat: number
  }
  seat: number
  /** Null in a private game. */
  rating_change: RatingChange | null
}
