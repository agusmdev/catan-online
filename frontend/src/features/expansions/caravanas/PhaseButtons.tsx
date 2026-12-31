import type { Play } from '@/features/game/screen/table'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'
import { find } from './moves'

const text = t.caravanas.prompt

/** The buttons near the thumb for a gift and for the camp. What needs the board is chosen there. */
export function PhaseButtons({ play, className }: { play: Play; className?: string }) {
  const { moves, busy, send } = play
  const phase = play.view.public.phase
  const isMarch =
    phase.type === 'expansion' &&
    phase.phase.type === 'caravanas' &&
    phase.phase.phase.type === 'march'
  if (isMarch) {
    // It waits for the first step (CF-LAN-4). Taking its place later would move what is there.
    const camp = find(moves, 'camp')[0]?.move ?? null
    return (
      <MoveButton className={className} move={camp} busy={busy} onMove={send}>
        {text.march.camp}
      </MoveButton>
    )
  }
  const owed =
    phase.type === 'expansion' &&
    phase.phase.type === 'caravanas' &&
    phase.phase.phase.type === 'gift' &&
    phase.phase.phase.owed.find(({ seat }) => seat === play.view.seat)?.count
  return find(moves, 'take_gift').map(({ own, move }) => (
    <MoveButton
      key={own.resource}
      variant="secondary"
      className={className}
      aria-label={text.gift.take(own.resource)}
      move={move}
      terms={owed || 0}
      busy={busy}
      onMove={send}
    >
      <ResourceSign resource={own.resource} />
    </MoveButton>
  ))
}
