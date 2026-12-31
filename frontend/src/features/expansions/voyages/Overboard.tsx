import { useState } from 'react'
import { Button } from '@/components/ui/button'
import type { Play } from '@/features/game/screen/table'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { t } from '@/i18n/es'
import { movesIn, send } from './moves'

const text = t.voyages.act

/**
 * To throw cargo away (R-VOY-136), behind a button of its own: it is seldom wanted, and nothing comes
 * back for it.
 */
export function Overboard({ play, className }: { play: Play; className?: string }) {
  const [isOpen, setIsOpen] = useState(false)
  const { expansion } = play.view.public
  const aboard =
    expansion?.type === 'voyages' &&
    JSON.stringify(expansion.game.players[play.view.seat].ships.map(({ cargo }) => cargo))
  const moves = movesIn(play.moves?.moves ?? []).filter(({ type }) => type === 'throw_away')
  if (moves.length === 0) return null
  return (
    <>
      <Button
        variant="secondary"
        className={className}
        aria-expanded={isOpen}
        onClick={() => setIsOpen(!isOpen)}
      >
        {isOpen ? text.keep : text.throwAway}
      </Button>
      {isOpen &&
        moves.map(
          (move, index) =>
            move.type === 'throw_away' && (
              <MoveButton
                // Whatever goes overboard, all of them are new buttons, which take no press at first: the
                // next one moves under the finger, or an equal cargo stays there.
                key={`${index} ${aboard}`}
                variant="secondary"
                className={className}
                move={send(move)}
                busy={play.busy}
                onMove={play.send}
              >
                {text.overboard(move.ship + 1, move.cargo)}
              </MoveButton>
            )
        )}
    </>
  )
}
