import type { PublicPlayer, Seat } from '@/lib/engine/contract'
import type { GamePlayer } from '@/lib/socket/messages'
import { t } from '@/i18n/es'
import type { Who } from '@/i18n/es/status'

const baseName = (player: GamePlayer | undefined) => {
  if (player?.type === 'bot') return t.status.player.bot
  return player?.player.display_name || t.status.player.unnamed
}

/**
 * The name of each seat, by seat. Names are not unique (backend/app/user/profile.py),
 * so equal ones get their colour: "Ana (azul)" and "Ana (blanco)".
 */
export function seatNames(
  players: GamePlayer[],
  seats: Pick<PublicPlayer, 'seat' | 'colour'>[]
): string[] {
  const { colour, withColour } = t.status.player
  const names = seats.map(({ seat }) => baseName(players.find(player => player.seat === seat)))
  const key = (name: string) => name.toLocaleLowerCase('es')
  return names.map((name, seat) => {
    const isShared = names.filter(other => key(other) === key(name)).length > 1
    return isShared ? withColour(name, colour[seats[seat].colour]) : name
  })
}

export const whoIs = (names: string[], me: Seat | null, seat: Seat): Who => ({
  name: names[seat],
  me: seat === me,
})
