import type { Avatar } from './user'

import type { RoomSettings } from '@/lib/socket/messages'

/** HTTP answers with the same shapes as the socket. */
export type { Room, RoomSettings } from '@/lib/socket/messages'

interface InvitingPlayer {
  display_name: string
  avatar: Avatar
}

/** What somebody with the code sees before they enter: names and avatars only. */
export interface RoomPreview {
  host: InvitingPlayer
  others: InvitingPlayer[]
  /** The game goes on: who has no seat can only watch it, and only if `can_watch`. */
  started: boolean
  can_watch: boolean
  /** They have a seat, and the way in leads back to it. */
  is_player: boolean
}

/** `PublicRoomResponse` of backend/app/modules/rooms/schemas.py. The code is the way in. */
export interface PublicRoom {
  code: string
  host: InvitingPlayer
  others: InvitingPlayer[]
  bots: number
  board: RoomSettings['board']
  players: number
  turn_seconds: number | null
}

export interface PublicRoomsPage {
  items: PublicRoom[]
  total: number
}

/** Somebody the host took out. They come back only if the host lets them. */
export interface RemovedPerson extends InvitingPlayer {
  id: string
  is_guest: boolean
}
