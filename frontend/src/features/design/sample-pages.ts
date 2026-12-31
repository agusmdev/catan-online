import type { Person, Room } from '@/lib/socket/messages'
import { t } from '@/i18n/es'
import type { Game, GameSeat, GamesResponse } from '@/types/game'
import type { Avatar, User } from '@/types/user'

/** Data for /dev/paginas only. The real pages get theirs from the server. */
const { names, you } = t.design.sample

export const user: User = {
  id: 'me',
  email: 'me@example.com',
  display_name: you,
  avatar: 'stag',
  is_guest: false,
  has_password: true,
  email_verified_at: null,
  is_email_verified: true,
}

const person = (id: string, name: string, avatar: Avatar): Person => ({
  user_id: id,
  display_name: name,
  avatar,
  is_guest: id === 'red',
})
const me = person(user.id, user.display_name, user.avatar)
const red = person('red', names.red, 'bear')

const base: Omit<Room, 'host' | 'seats'> = {
  room_id: 'sample',
  version: 1,
  code: 'K7M2QX4R',
  settings: {
    board: 'variable',
    expansion: null,
    players: 4,
    turn_seconds: 120,
    bots: 'medium',
  },
  game_id: null,
}

/** The player's own room: a friend, a bot and a free place. */
export const ownRoom: Room = {
  ...base,
  host: me.user_id,
  seats: [
    {
      seat: 0,
      colour: 'blue',
      occupant: { type: 'person', player: me, ready: true, connected: true },
    },
    {
      seat: 1,
      colour: 'red',
      occupant: { type: 'person', player: red, ready: true, connected: true },
    },
    { seat: 2, colour: 'orange', occupant: { type: 'bot', level: 'medium' } },
    { seat: 3, colour: null, occupant: { type: 'empty' } },
  ],
}

/** The room of a friend, full, before the player has chosen a colour. */
export const friendRoom: Room = {
  ...base,
  host: red.user_id,
  seats: [
    {
      seat: 0,
      colour: 'red',
      occupant: { type: 'person', player: red, ready: true, connected: true },
    },
    {
      seat: 1,
      colour: null,
      occupant: { type: 'person', player: me, ready: false, connected: true },
    },
    {
      seat: 2,
      colour: 'white',
      occupant: {
        type: 'person',
        player: person('white', names.white, 'eagle'),
        ready: true,
        connected: false,
      },
    },
    { seat: 3, colour: 'orange', occupant: { type: 'bot', level: 'hard' } },
  ],
}

const seat = (number: number, player: Person | null, more: Partial<GameSeat> = {}): GameSeat => ({
  seat: number,
  player: player && {
    id: player.user_id,
    display_name: player.display_name,
    avatar: player.avatar as Avatar,
    is_guest: player.is_guest,
  },
  bot_level: player ? null : 'medium',
  colour: null,
  ready: true,
  points: null,
  place: null,
  outcome: null,
  left: false,
  ...more,
})
const game = (id: string, more: Partial<Game>): Game => ({
  id,
  status: 'running',
  kind: 'private',
  board: 'variable',
  players: 4,
  turn_seconds: 120,
  bots: 'medium',
  invite_code: null,
  host_id: me.user_id,
  seats: [
    seat(0, me),
    seat(1, red),
    seat(2, person('white', names.white, 'eagle')),
    seat(3, person('orange', names.orange, 'dragon')),
  ],
  seq: 1,
  awaited_seats: [0],
  created_at: '2026-12-20T18:00:00Z',
  started_at: '2026-12-20T18:05:00Z',
  finished_at: null,
  winner_seat: null,
  ...more,
})
const list = (...items: Game[]): GamesResponse => ({ items, total: items.length })

export const openGames = list(game('a', {}), game('b', { awaited_seats: [2], kind: 'ranked' }))
export const recentGames = list(
  game('c', {
    status: 'finished',
    finished_at: '2026-12-18T20:00:00Z',
    winner_seat: 0,
    seats: [seat(0, me, { points: 10, place: 1 }), seat(1, red), seat(2, null), seat(3, null)],
  }),
  game('d', {
    status: 'finished',
    kind: 'ranked',
    finished_at: '2026-12-15T20:00:00Z',
    winner_seat: 1,
    seats: [seat(0, me, { points: 8, place: 2 }), seat(1, red), seat(2, null)],
  })
)
