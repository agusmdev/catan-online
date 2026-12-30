import type { Colour, Seat } from '@/lib/engine/contract'
import type { GamePlayer } from '@/lib/socket/messages'
import type { FinishedGame } from '@/types/finished-game'
import type { GameSeat } from '@/types/game'
import { seatNames } from '../status/names'

/** The seats of a finished game as the panels of the game screen take them. */
export function playersOf({ seats }: FinishedGame): GamePlayer[] {
  return seats.map(({ seat, player, bot_level }) =>
    bot_level && !player
      ? { type: 'bot', seat, level: bot_level }
      : {
          type: 'person',
          seat,
          // Without a player, the account is gone: the panels then say only "Jugador".
          player: {
            user_id: player?.id ?? '',
            display_name: player?.display_name ?? '',
            avatar: player?.avatar ?? '',
            is_guest: player?.is_guest ?? false,
          },
          connected: true,
          control: { type: 'player' },
        }
  )
}

/** One player on the summary page. */
export interface EndPlayer {
  seat: Seat
  name: string
  colour: Colour
  avatar?: NonNullable<GameSeat['player']>['avatar']
  me: boolean
}

/** By seat. */
export function endPlayers(game: FinishedGame, userId: string | undefined): EndPlayer[] {
  // Every seat has a colour once the game starts (O-SEAT-1).
  const seats = game.seats.map(seat => ({ ...seat, colour: seat.colour ?? 'white' }))
  const names = seatNames(playersOf(game), seats)
  return seats.map(({ seat, colour, player }) => ({
    seat,
    name: names[seat],
    colour,
    avatar: player?.avatar,
    me: player !== null && player.id === userId,
  }))
}
