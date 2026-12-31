import { Crest } from '@/components/Crest'
import { Button } from '@/components/ui/button'
import type { Play } from '@/features/game/screen/table'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'

/**
 * What the phases of Mareas ask with one tap: the card of a fair (R-MAR-21), or whom the corsair
 * robs (R-MAR-43).
 */
export function PhaseButtons({ play, className }: { play: Play; className?: string }) {
  const { players } = play.view.public
  return play.moves?.moves.map(move => {
    if (move.type !== 'expansion' || move.move.type !== 'mareas') return null
    const { move: inner } = move.move
    if (inner.type === 'choose_good') {
      return (
        <Button
          key={inner.resource}
          variant="secondary"
          className={className}
          disabled={play.busy}
          aria-label={t.mareas.choose.take(inner.resource)}
          onClick={() => play.send(move)}
        >
          <ResourceSign resource={inner.resource} />
        </Button>
      )
    }
    if (inner.type !== 'steal_at_sea') return null
    const { colour, resource_cards: cards } = players[inner.seat]
    return (
      <Button
        key={inner.seat}
        variant="secondary"
        className={className}
        disabled={play.busy}
        aria-label={t.robber.steal.from(play.names[inner.seat], cards)}
        onClick={() => play.send(move)}
      >
        <Crest colour={colour} className="h-7 shrink-0" />
        <span className="min-w-0 truncate">{play.names[inner.seat]}</span>
      </Button>
    )
  })
}
