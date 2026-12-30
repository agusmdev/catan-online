/** The shapes of backend/app/modules/friends/schemas.py. `player` is always the other person. */
import type { RoomSettings } from './room'
import type { Avatar } from './user'

/** What anybody may see of a player: `PublicProfileResponse`. */
export interface Profile {
  id: string
  display_name: string
  avatar: Avatar
  is_guest: boolean
}

export type Presence = 'offline' | 'online' | 'in_room' | 'in_game'

export interface Friend {
  player: Profile
  friends_since: string
  presence: Presence
}

export interface FriendRequest {
  player: Profile
  asked_at: string
}

/** `friends` when the other person had asked first. */
export interface FriendRequestResult {
  player: Profile
  status: 'asked' | 'friends'
}

export interface RoomInvitation {
  id: string
  player: Profile
  settings: RoomSettings
  /** How many people are in the room. */
  people: number
  sent_at: string
  expires_at: string
}

export interface Page<Item> {
  items: Item[]
  total: number
  page: number
  pages: number
}
