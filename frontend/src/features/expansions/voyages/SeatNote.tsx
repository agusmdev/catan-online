import { SheetIcon } from '@/features/game/hand/art'
import { Stat } from '@/features/game/status/Stat'
import { t } from '@/i18n/es'
import type { PublicView, Seat } from '@/lib/engine/contract'

/** The silver of a player. Everybody sees it (O-VOY-2). */
export function SeatNote({ view, seat }: { view: PublicView; seat: Seat }) {
  if (view.expansion?.type !== 'voyages') return null
  const { silver } = view.expansion.game.players[seat]
  return (
    <Stat
      icon={<SheetIcon name="voyages/silver" />}
      value={silver}
      label={t.voyages.shop.have(silver)}
    />
  )
}
