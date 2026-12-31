import { Button } from '@/components/ui/button'
import type { Play } from '@/features/game/screen/table'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'
import type { CaravanasMove, Move } from '@/lib/engine/contract'

const text = t.caravanas.prompt

/** The move of Caravanas inside a move, or null for any other. */
export const caravanasMove = (move: Move): CaravanasMove | null =>
  move.type === 'expansion' && move.move.type === 'caravanas' ? move.move.move : null

/** The buttons near the thumb for a gift and for the camp. What needs the board is chosen there. */
export function PhaseButtons({ play, className }: { play: Play; className?: string }) {
  return play.moves?.moves.map(move => {
    const own = caravanasMove(move)
    if (own?.type === 'take_gift') {
      return (
        <Button
          key={own.resource}
          variant="secondary"
          className={className}
          disabled={play.busy}
          aria-label={text.gift.take(own.resource)}
          onClick={() => play.send(move)}
        >
          <ResourceSign resource={own.resource} />
        </Button>
      )
    }
    if (own?.type === 'camp') {
      return (
        <Button
          key="camp"
          className={className}
          disabled={play.busy}
          onClick={() => play.send(move)}
        >
          {text.march.camp}
        </Button>
      )
    }
    return null
  })
}
