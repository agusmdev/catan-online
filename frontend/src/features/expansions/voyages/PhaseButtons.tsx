import { Crest } from '@/components/Crest'
import type { Play } from '@/features/game/screen/table'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { t } from '@/i18n/es'
import { movesIn, send } from './moves'

const text = t.voyages.act

/** Whom the raider robs (R-VOY-127). Where trouble goes is chosen on the board. */
export function PhaseButtons({ play, className }: { play: Play; className?: string }) {
  const { players } = play.view.public
  return movesIn(play.moves?.moves ?? []).map(move => {
    if (move.type !== 'raid') return null
    const { colour, resource_cards: cards } = players[move.seat]
    return (
      <MoveButton
        key={move.seat}
        variant="secondary"
        className={className}
        aria-label={text.raid(play.names[move.seat], cards)}
        move={send(move)}
        busy={play.busy}
        onMove={play.send}
      >
        <Crest colour={colour} className="h-7 shrink-0" />
        <span className="min-w-0 truncate">{play.names[move.seat]}</span>
      </MoveButton>
    )
  })
}
