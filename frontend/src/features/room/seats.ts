import { COLOUR_VALUES, type Colour, type Seat } from '@/lib/engine/contract'
import type { Room, RoomSeat, SeatPerson, Uuid } from '@/lib/socket/messages'
import { t } from '@/i18n/es'

export type PersonSeat = RoomSeat & { occupant: SeatPerson }

const text = t.room

const isPerson = (seat: RoomSeat): seat is PersonSeat => seat.occupant.type === 'person'

export const peopleOf = (room: Room) => room.seats.filter(isPerson)

export const seatOf = (room: Room, userId: Uuid | undefined) =>
  peopleOf(room).find(({ occupant }) => occupant.player.user_id === userId)

const shownName = ({ occupant }: PersonSeat) => occupant.player.display_name || text.seats.unnamed

/** The name in a sentence. Names are not unique: equal ones get their seat, "Ana (lugar 2)". */
export function nameIn(room: Room, seat: PersonSeat): string {
  const name = shownName(seat)
  const key = name.toLocaleLowerCase('es')
  const isShared =
    peopleOf(room).filter(other => shownName(other).toLocaleLowerCase('es') === key).length > 1
  return isShared ? text.seats.withSeat(name, seat.seat) : name
}

export function hostName(room: Room): string {
  const host = seatOf(room, room.host)
  return host ? nameIn(room, host) : text.seats.unnamed
}

/** What the game still waits for (WS-ROOM-1): empty when the host can start. */
export function missingIn(room: Room): string[] {
  const empty = room.seats.filter(({ occupant }) => occupant.type === 'empty').length
  const notReady = peopleOf(room).filter(
    ({ occupant }) => occupant.player.user_id !== room.host && !occupant.ready
  )
  return [
    ...(empty ? [text.begin.emptySeats(empty)] : []),
    ...(notReady.length ? [text.begin.notReady(notReady.map(seat => nameIn(room, seat)))] : []),
  ]
}

export interface ColourChoice {
  colour: Colour
  /** Who has it. */
  owner: { name: string; seat: Seat } | null
  /** R-FIX-6: with 3 players the official beginner board leaves white out. */
  unused: boolean
}

export function colourChoices(room: Room, me: PersonSeat): ColourChoice[] {
  const { board, players } = room.settings
  // Green and brown came with the large board (R-BIG-7).
  const offered = COLOUR_VALUES.filter(
    colour => players > 4 || (colour !== 'green' && colour !== 'brown')
  )
  return offered.map(colour => {
    const owner = room.seats.find(seat => seat.colour === colour && seat.seat !== me.seat)
    const name = owner && (isPerson(owner) ? nameIn(room, owner) : text.seats.number(owner.seat))
    return {
      colour,
      owner: owner && name ? { name, seat: owner.seat } : null,
      unused: colour === 'white' && board === 'fixed' && players === 3,
    }
  })
}
