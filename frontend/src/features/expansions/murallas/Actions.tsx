import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { ActionRow } from '@/features/game/hand/ActionRow'
import type { Play } from '@/features/game/screen/table'
import {
  MURALLAS_ACTION_CARD_VALUES,
  type MurallasActionCard,
  type SeatView,
} from '@/lib/engine/contract'
import type { OwnCards } from '../parts'
import { ActionDialog } from './ActionDialog'
import { actionsOf, branchOf, findMoves, GOOD_OF, murallasOf, ownMoves } from './facts'
import { PLACED } from './pieces'
import { actionPicture, ActionPicture } from './signs'
import { RULES } from './rules'
import { words } from './texts'

const text = words.hand

const heldOf = (view: SeatView) => {
  const actions = actionsOf(view)
  return MURALLAS_ACTION_CARD_VALUES.flatMap(card =>
    actions?.[card] ? [{ card, count: actions[card] }] : []
  )
}
const isPlaced = (card: MurallasActionCard) => PLACED.some(placed => placed === card)

/** Why an action card cannot be played now. Whether it can comes only from the legal moves. */
function blockedReason({ public: all, seat }: SeatView, card: MurallasActionCard): string {
  const { blocked } = text
  const { phase } = all
  if (!(phase.type === 'main' && phase.turn.active === seat)) return blocked.waiting
  if ((murallasOf(all)?.turn.actions_played ?? 0) >= RULES.actionsPlayed) return blocked.limit
  return blocked[card]
}

/** The own action cards: what each does, playing it, selling it, and why not. */
function Actions({ play, onPlace }: { play: Play; onPlace: (piece: string) => void }) {
  const { view, legal, busy } = play
  const all = murallasOf(view.public)
  const [chosen, setChosen] = useState<{ card: MurallasActionCard; to: 'play' | 'sell' } | null>(
    null
  )
  const moves = ownMoves(legal?.expansion)
  const plays = findMoves(moves, 'play_action')
  const sales = findMoves(moves, 'sell_action')
  const canPlay = (card: MurallasActionCard) => plays.some(({ own }) => own.action.type === card)
  const canSell = (card: MurallasActionCard) => sales.some(({ own }) => own.card === card)
  // The time ran out with the question open: forget it, or it would open again next turn.
  if (chosen && !(chosen.to === 'play' ? canPlay(chosen.card) : canSell(chosen.card)))
    setChosen(null)
  if (!all) return null
  const held = heldOf(view)
  const { phase } = view.public
  const isTurn = phase.type === 'main' && phase.turn.active === view.seat

  return (
    <section aria-label={text.title}>
      <p className="text-sm text-muted-foreground">
        {isTurn && all.turn.actions_played > 0 ? text.played(all.turn.actions_played) : text.most}
      </p>
      {held.length === 0 && <p className="py-2">{text.empty}</p>}
      <ul className="divide-y divide-line">
        {held.map(({ card, count }) => {
          const branch = branchOf(card)
          const good = GOOD_OF[branch]
          return (
            <ActionRow
              key={card}
              picture={
                <span className="block w-[60px]">
                  <ActionPicture card={card} />
                </span>
              }
              title={words.actions[card]}
              note={count > 1 ? text.copies(count) : text.of(branch)}
            >
              <p className="text-sm">{words.effect[card]}</p>
              {!canPlay(card) && (
                <p className="text-sm text-muted-foreground">{blockedReason(view, card)}</p>
              )}
              {isTurn && !canSell(card) && view.public.supply[good] === undefined && (
                <p className="text-sm text-muted-foreground">{text.noSale(good)}</p>
              )}
              <div className="mt-2 flex flex-wrap gap-2">
                <Button
                  variant="secondary"
                  className="px-4"
                  aria-label={text.playNamed(card)}
                  disabled={busy || !canPlay(card)}
                  onClick={() => (isPlaced(card) ? onPlace(card) : setChosen({ card, to: 'play' }))}
                >
                  {text.play}
                </Button>
                <Button
                  variant="ghost"
                  className="px-3"
                  aria-label={text.sellNamed(card)}
                  disabled={busy || !canSell(card)}
                  onClick={() => setChosen({ card, to: 'sell' })}
                >
                  {text.sell}
                </Button>
              </div>
            </ActionRow>
          )
        })}
      </ul>
      <p className="border-t border-line pt-2 text-sm text-muted-foreground">
        {text.decks(all.deck_left)}
      </p>
      {chosen && (
        <ActionDialog
          key={`${chosen.card} ${chosen.to}`}
          {...chosen}
          play={play}
          onClose={() => setChosen(null)}
        />
      )}
    </section>
  )
}

export const ownCards: OwnCards = {
  title: text.title,
  count(view, seat) {
    const held = murallasOf(view)?.held[seat]
    return held ? held.works + held.fair + held.watch : 0
  },
  held: view =>
    heldOf(view).flatMap(({ card, count }) =>
      Array.from({ length: count }, (_, copy) => ({
        id: `${card}${copy}`,
        name: words.actions[card],
        picture: actionPicture(card),
        about: words.effect[card],
      }))
    ),
  Panel: Actions,
}
