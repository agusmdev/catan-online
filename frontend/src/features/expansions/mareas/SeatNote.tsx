import { GameIcon } from '@/components/GameIcon'
import { Stat } from '@/features/game/status/Stat'
import { t } from '@/i18n/es'
import type { PublicView, Seat } from '@/lib/engine/contract'
import { flagsOf } from './goal'

/** The flags of a player (R-MAR-30), in the row of their numbers. */
export function SeatNote({ view, seat }: { view: PublicView; seat: Seat }) {
  if (view.expansion?.type !== 'mareas') return null
  const flags = flagsOf(view.expansion, seat)
  return <Stat icon={<GameIcon name="flag" />} value={flags} label={t.mareas.guide.flags(flags)} />
}
