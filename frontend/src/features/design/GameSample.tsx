import { useState } from 'react'
import { positions } from '@/features/board/dev/positions'
import { GameScreen } from '@/features/game/screen/GameScreen'
import type { SeatView } from '@/lib/engine/contract'
import type { LiveGame } from '@/lib/socket/hooks'
import type { GamePerson } from '@/lib/socket/messages'
import { HAND, PLAYERS } from './sample-game'

const nothing = () => {}

/** The late position, with the hand and the names of the design page. */
export const exampleView: SeatView = {
  ...positions.late,
  own: {
    ...positions.late.own,
    resources: HAND,
    points: positions.late.public.players[0].public_points,
  },
  public: {
    ...positions.late.public,
    players: positions.late.public.players.map((player, seat) => ({
      ...player,
      resource_cards: PLAYERS[seat].cards,
      development_cards: seat === 0 ? 0 : (PLAYERS[seat].developments ?? 0),
      played: { ...player.played, knight: PLAYERS[seat].knights },
      route_length: PLAYERS[seat].road,
    })),
  },
}

const person = (seat: number, name: string): GamePerson => ({
  type: 'person',
  seat,
  player: {
    user_id: `00000000-0000-4000-8000-00000000000${seat}`,
    display_name: name,
    avatar: 'bear',
    is_guest: false,
  },
  connected: true,
  control: { type: 'player' },
})

/** The real game screen with an example game: it looks as in a game, and no move goes anywhere. */
export function GameSample() {
  const [live] = useState((): LiveGame => {
    const now = Date.now()
    return {
      connection: 'online',
      following: { status: 'live' },
      pending: null,
      failure: null,
      reactions: [],
      game: {
        game_id: '00000000-0000-4000-8000-000000000000',
        seq: 1,
        ranked: false,
        view: exampleView,
        clocks: {
          server_time: now,
          seats: [
            {
              type: 'running',
              seat: 0,
              deadline: now + 90_000,
              total_ms: 90_000,
            },
          ],
        },
        arrivedAt: performance.now(),
        players: PLAYERS.map(({ name }, seat) => person(seat, name)),
        log: [],
        outcome: null,
        delay_ms: 0,
      },
    }
  })
  return (
    <GameScreen
      live={live}
      actions={{ sendMove: nothing, resumePlay: nothing, react: nothing, tryAgain: nothing }}
    />
  )
}
