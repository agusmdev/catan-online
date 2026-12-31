import { Button } from '@/components/ui/button'
import type { Play } from '@/features/game/screen/table'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'
import type { Move } from '@/lib/engine/contract'

/** The good that a move takes from a fair, or null for any other move. */
const goodOf = (move: Move) =>
  move.type === 'expansion' &&
  move.move.type === 'mareas' &&
  move.move.move.type === 'choose_good' &&
  move.move.move.resource

/** One button for each card that the player may take from a fair (R-MAR-21). */
export function GoodButtons({ play, className }: { play: Play; className?: string }) {
  return play.moves?.moves.map(move => {
    const good = goodOf(move)
    if (!good) return null
    return (
      <Button
        key={good}
        variant="secondary"
        className={className}
        disabled={play.busy}
        aria-label={t.mareas.choose.take(good)}
        onClick={() => play.send(move)}
      >
        <ResourceSign resource={good} />
      </Button>
    )
  })
}
