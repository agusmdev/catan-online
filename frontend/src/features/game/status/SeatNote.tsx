import { partsOf } from '@/features/expansions/registry'
import type { PublicView, Seat } from '@/lib/engine/contract'

/** What the expansion of this game adds to the numbers of a player. */
export function SeatNote({ view, seat }: { view: PublicView; seat: Seat }) {
  const Note = view.expansion && partsOf(view.expansion).SeatNote
  return Note ? <Note view={view} seat={seat} /> : null
}
