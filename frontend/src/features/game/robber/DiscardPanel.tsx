import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { RESOURCE_VALUES, type CardKind, type Move } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import { ResourceTiles } from '../trade/ResourceTiles'
import { useDraft } from '../drafts'
import { CardPicker } from '../hand/CardPicker'
import { NO_RESOURCES, totalOf } from '../hand/resources'

const text = t.robber.discard

interface DiscardPanelProps {
  legal: LegalLookup
  /** More cards than this are too many. */
  most: number
  kinds: readonly CardKind[]
  busy: boolean
  onMove: (move: Move) => void
}

/**
 * Choosing what to give back after a seven (R-SEVEN-1). The button that sends it repeats the
 * number, and the line above it the cards: a discard cannot be taken back (O-MOVE-5).
 * Mount it again for each seven. Size: from 17rem wide, about 19rem high.
 */
export function DiscardPanel({ legal, most, kinds, busy, onMove }: DiscardPanelProps) {
  const [cards, setCards] = useDraft('discard', () => NO_RESOURCES)
  const limit = legal.discard
  if (!limit) return null
  const left = limit.count - totalOf(cards)
  const suggested = legal.defaultMove?.type === 'discard' ? legal.defaultMove.cards : null
  return (
    <>
      <p className="mb-3 text-muted-foreground [@media(max-height:800px)]:hidden">
        {text.why(totalOf(limit.cards), most)}
      </p>
      <div className="grid justify-items-center gap-3 [@media(max-height:500px)]:sm:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] [@media(max-height:500px)]:sm:items-end [@media(max-height:500px)]:sm:gap-x-6">
        {kinds.length > RESOURCE_VALUES.length ? (
          // Two rows of cards would not fit in the sheet of a phone: signs do.
          <div className="w-full">
            <ResourceTiles
              label={text.pick(limit.count)}
              kinds={kinds}
              value={cards}
              max={left > 0 ? limit.cards : cards}
              held={limit.cards}
              onChange={setCards}
              onBlocked={() => undefined}
            />
          </div>
        ) : (
          <CardPicker
            className="w-full"
            label={text.pick(limit.count)}
            available={limit.cards}
            value={cards}
            onChange={setCards}
            total={limit.count}
          />
        )}
        <div className="sticks-low -mb-4 grid w-full gap-2 bg-background pt-1 pb-4">
          <p role="status" className="min-h-6 text-sm text-pretty text-muted-foreground">
            {left > 0 ? text.left(left) : text.summary(cards)}
          </p>
          <div className="flex flex-wrap gap-2">
            {totalOf(cards) === 0 && suggested ? (
              <Button variant="ghost" className="px-2" onClick={() => setCards(suggested)}>
                {text.suggest}
              </Button>
            ) : (
              <Button variant="ghost" className="px-2" onClick={() => setCards(NO_RESOURCES)}>
                {text.clear}
              </Button>
            )}
            <Button
              className="shrink grow basis-36 px-2"
              disabled={left !== 0}
              loading={busy}
              onClick={() => onMove({ type: 'discard', cards })}
            >
              {text.confirm(limit.count)}
            </Button>
          </div>
        </div>
      </div>
    </>
  )
}
