import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import type { LegalMoves, Move, PlayableCard, SeatView } from '@/lib/engine/contract'
import { ActionRow } from './ActionRow'
import { CardPicture } from './art'
import { canPlay, heldCards, victoryCards } from './hand-state'
import { PlayCardDialog } from './PlayCardDialog'

interface DevelopmentCardsProps {
  /** Only a player has these: a spectator's view has no cards to show. */
  view: SeatView
  /** Null while the engine has not answered: no card can be played. */
  legal: LegalMoves | null
  /** A move is on its way: every button waits. */
  busy?: boolean
  onMove: (move: Move) => void
  className?: string
}

/**
 * My development cards: what each does, whether I can play it now and why not.
 * Size: at least 18rem wide, 5.75rem high for each kind of card I hold.
 */
export function DevelopmentCards({
  view,
  legal,
  busy = false,
  onMove,
  className,
}: DevelopmentCardsProps) {
  const text = t.hand.development
  const [chosen, setChosen] = useState<PlayableCard | null>(null)
  const held = heldCards(view, legal)
  const victory = victoryCards(view)
  // The time ran out with the dialog open: forget it, or it would open again next turn.
  if (chosen && !canPlay(legal, chosen)) setChosen(null)

  if (held.length === 0 && victory === 0)
    return <p className="text-muted-foreground">{text.empty}</p>

  return (
    <section aria-label={text.title} className={className}>
      <ul className="divide-y divide-line">
        {held.map(({ card, count, bought, playable, reason }) => (
          <ActionRow
            key={card}
            picture={
              <span className="block w-12">
                <CardPicture card={card} />
              </span>
            }
            title={text.name(card)}
            note={count > 1 && text.copies(count)}
            action={
              <Button
                variant="secondary"
                disabled={busy || !playable}
                aria-label={text.playNamed(card)}
                onClick={() => setChosen(card)}
              >
                {text.play}
              </Button>
            }
          >
            <p className="text-sm">{text.effect[card]}</p>
            {reason && <p className="text-sm text-muted-foreground">{reason}</p>}
            {playable && bought > 0 && (
              <p className="text-sm text-muted-foreground">{text.alsoNew(bought)}</p>
            )}
          </ActionRow>
        ))}
        {victory > 0 && (
          <ActionRow
            picture={
              // A fan: each card shows at least the third with its sign.
              <span className="flex">
                {Array.from({ length: victory }, (_, copy) => (
                  <span key={copy} className="-ml-8 block w-12 first:ml-0">
                    <CardPicture card="victory_point" copy={copy} />
                  </span>
                ))}
              </span>
            }
            title={text.name('victory_point')}
            note={victory > 1 && text.copies(victory)}
          >
            <p className="text-sm">
              {text.victory(victory, view.public.phase.type !== 'finished')}
            </p>
          </ActionRow>
        )}
      </ul>

      {chosen && legal && (
        <PlayCardDialog
          key={chosen}
          card={chosen}
          legal={legal}
          roadsLeft={view.public.players[view.seat].roads_left}
          busy={busy}
          onPlay={move => {
            setChosen(null)
            onMove(move)
          }}
          onClose={() => setChosen(null)}
        />
      )}
    </section>
  )
}
