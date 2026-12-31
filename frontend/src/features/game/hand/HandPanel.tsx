import { hasDevelopments } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import type { LegalMoves, Move, SeatView } from '@/lib/engine/contract'
import { BuyPanel } from './BuyPanel'
import { DevelopmentCards } from './DevelopmentCards'
import type { PlacedItem } from './hand-state'
import { kindsOf } from './kinds'
import { totalOf } from './resources'
import { ResourceHand } from './ResourceHand'
import { SupplyPanel } from './SupplyPanel'

interface HandPanelProps {
  view: SeatView
  legal: LegalMoves | null
  placing?: PlacedItem | null
  busy?: boolean
  onPlace: (item: PlacedItem) => void
  onMove: (move: Move) => void
  /**
   * The place of the discard sheet and the trade panel: it takes the
   * room of the shop and the development cards, and the hand stays in view.
   */
  task?: React.ReactNode
}

/**
 * Everything I hold and can buy, in one column, for a side panel or a sheet. A
 * small screen can also place each part on its own.
 * Size: from 18rem to 26rem wide, as high as it needs.
 */
export function HandPanel({ view, legal, placing, busy, onPlace, onMove, task }: HandPanelProps) {
  const { own, public: game, seat } = view
  return (
    <div className="flex max-w-104 min-w-72 flex-col gap-4">
      <section>
        <div className="mb-1 flex items-baseline justify-between">
          <h2 className="text-xl">{t.hand.title}</h2>
          <p className="text-sm text-muted-foreground">{t.hand.total(totalOf(own.resources))}</p>
        </div>
        <ResourceHand cards={own.resources} kinds={kindsOf(game)} />
      </section>
      {task ?? (
        <>
          <section>
            <h2 className="text-xl">{t.hand.buy.title}</h2>
            <BuyPanel {...{ view, legal, placing, busy, onPlace, onMove }} />
          </section>
          {hasDevelopments(game) && (
            <section>
              <h2 className="text-xl">{t.hand.development.title}</h2>
              <DevelopmentCards {...{ view, legal, busy, onMove }} />
            </section>
          )}
        </>
      )}
      <section>
        <h2 className="mb-2 text-xl">{t.hand.bank.title}</h2>
        <SupplyPanel
          supply={game.supply}
          rates={game.players[seat].rates}
          deckCards={hasDevelopments(game) ? game.deck_cards : null}
          kinds={kindsOf(game)}
        />
      </section>
    </div>
  )
}
