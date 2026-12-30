import { Crest } from '@/components/Crest'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import type { Move, SeatView } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'

const text = t.robber.steal

interface StealButtonsProps {
  view: SeatView
  /** By seat, from `seatNames`. */
  names: string[]
  legal: LegalLookup
  busy: boolean
  onMove: (move: Move) => void
}

/**
 * Whom to steal from, when there are two or three (R-ROB-4): one tap, in the action bar, with the
 * board in view. Opponents with no cards can be chosen too.
 */
export function StealButtons({ view, names, legal, busy, onMove }: StealButtonsProps) {
  return (
    <div
      role="group"
      aria-label={text.ask}
      // A column when the bar is narrow: who it is about must be read whole.
      className="grid min-w-0 flex-1 grid-cols-[repeat(auto-fit,minmax(min(100%,9rem),1fr))] gap-2"
    >
      {[...legal.victims].map(([seat, move]) => {
        const { colour, resource_cards: cards } = view.public.players[seat]
        return (
          <Button
            key={seat}
            variant="secondary"
            className="h-auto min-h-touch min-w-0 justify-start gap-2 px-2 py-1"
            aria-label={text.from(names[seat], cards)}
            disabled={busy}
            onClick={() => onMove(move)}
          >
            <Crest colour={colour} className="h-7 shrink-0" />
            <span className="min-w-0 text-left leading-tight">
              <span className="block wrap-anywhere">{names[seat]}</span>
              <span className="block text-xs font-normal text-muted-foreground">
                {text.cards(cards)}
              </span>
            </span>
          </Button>
        )
      })}
    </div>
  )
}
