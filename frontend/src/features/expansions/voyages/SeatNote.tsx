import { SheetIcon } from '@/features/game/hand/art'
import { Stat } from '@/features/game/status/Stat'
import { t } from '@/i18n/es'
import { VOYAGES_PEOPLE_VALUES, type PublicView, type Seat } from '@/lib/engine/contract'
import { hasMission } from './rules'

/** How many favours a player has, also those that wait for the next turn. Everybody sees them (O-VOY-102). */
export function SeatNote({ view, seat }: { view: PublicView; seat: Seat }) {
  if (view.expansion?.type !== 'voyages') return null
  const { scenario, players } = view.expansion.game
  if (!hasMission(scenario, 'trust')) return null
  const owed = VOYAGES_PEOPLE_VALUES.filter(people => players[seat].favours[people] > 0)
  return (
    <Stat
      icon={<SheetIcon name="voyages/favour" />}
      value={owed.length}
      label={t.voyages.guide.owed(owed)}
    />
  )
}
