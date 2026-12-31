import { SheetIcon } from '@/features/game/hand/art'
import type { Play } from '@/features/game/screen/table'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { t } from '@/i18n/es'
import { movesIn, send } from './moves'

/** Ends the building part of the turn and starts the voyage (R-VOY-20). Without a ship there is none. */
export function SetSail({ play, className }: { play: Play; className?: string }) {
  const { expansion } = play.view.public
  if (expansion?.type !== 'voyages') return null
  if (expansion.game.players[play.view.seat].ships.length === 0) return null
  const canSail = movesIn(play.moves?.moves ?? []).some(({ type }) => type === 'set_sail')
  return (
    <MoveButton
      variant="secondary"
      className={className}
      move={canSail ? send({ type: 'set_sail' }) : null}
      busy={play.busy}
      onMove={play.send}
    >
      <SheetIcon name="voyages/set-sail" className="size-6 shrink-0" />
      {t.voyages.act.set_sail}
    </MoveButton>
  )
}
