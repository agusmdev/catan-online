import type { RemovedPerson } from './room'

/** What the people of a room know about who finds it and who watches their game. */
export interface Spectators {
  /** The room is in the list of public rooms. */
  public: boolean
  allowed: boolean
  delay_ms: number
  limit: number
  watching: number
  /** Only for the host. */
  people: RemovedPerson[] | null
}

/** What the link of a room gives to somebody who only wants to watch. */
export interface WatchAnswer {
  game_id: string
  delay_ms: number
  /** Null: the game did not start yet. */
  opens_in_ms: number | null
  /** They have a seat, and go in as players. */
  is_player: boolean
}
