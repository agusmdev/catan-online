import { Button } from '@/components/ui/button'
import { useDraft } from '@/features/game/drafts'
import { CardPicker } from '@/features/game/hand/CardPicker'
import { NO_RESOURCES, totalOf } from '@/features/game/hand/resources'
import type { Play } from '@/features/game/screen/table'
import { t } from '@/i18n/es'
import { MOST } from './rules'

const text = t.caravanas.bid

/** Choosing 0 to 5 cards of the hand for the caravan (CF-LAN-2). The button says how many. */
export default function Bid({ play: { view, busy, send } }: { play: Play }) {
  const [cards, setCards] = useDraft('bid', () => NO_RESOURCES)
  const count = totalOf(cards)
  return (
    <>
      <p className="mb-3 text-muted-foreground [@media(max-height:500px)]:sr-only">{text.about}</p>
      {/* In a low window the button stands beside the cards, as in a discard. */}
      <div className="grid justify-items-center [@media(max-height:500px)]:sm:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] [@media(max-height:500px)]:sm:items-end [@media(max-height:500px)]:sm:gap-x-6">
        <CardPicker
          className="w-full"
          label={text.pick}
          available={view.own.resources}
          value={cards}
          onChange={setCards}
          total={MOST.bid}
        />
        <div className="sticks-low -mb-4 flex w-full flex-wrap gap-2 bg-background pt-3 pb-4">
          {count > 0 && (
            <Button variant="ghost" className="px-2" onClick={() => setCards(NO_RESOURCES)}>
              {t.robber.discard.clear}
            </Button>
          )}
          <Button
            className="shrink grow basis-36 px-2"
            loading={busy}
            onClick={() =>
              send({
                type: 'expansion',
                move: { type: 'caravanas', move: { type: 'place_bid', cards } },
              })
            }
          >
            {text.send(count)}
          </Button>
        </div>
      </div>
    </>
  )
}
