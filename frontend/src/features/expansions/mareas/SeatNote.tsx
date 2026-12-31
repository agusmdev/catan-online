import { Stat } from '@/features/game/status/Stat'
import { t } from '@/i18n/es'
import type { PublicView, Seat } from '@/lib/engine/contract'
import { flagsOf, mareasOf } from './goal'
import { Sign } from './signs'

/** The flags of a player (R-MAR-30), in the row of their numbers. */
export function SeatNote({ view, seat }: { view: PublicView; seat: Seat }) {
  const mareas = mareasOf(view)
  if (!mareas) return null
  const flags = flagsOf(mareas, seat)
  return <Stat icon={<Sign name="flag" />} value={flags} label={t.mareas.guide.flags(flags)} />
}
