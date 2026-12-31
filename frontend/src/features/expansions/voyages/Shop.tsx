import { SheetIcon } from '@/features/game/hand/art'
import { ActionRow } from '@/features/game/hand/ActionRow'
import type { Play } from '@/features/game/screen/table'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'
import { RESOURCE_VALUES } from '@/lib/engine/contract'
import { movesIn, send } from './moves'
import { Overboard } from './Overboard'
import { NUMBERS } from './rules'

const text = t.voyages.shop
const { card_price: price, cards_most: most } = NUMBERS

/** One card of my choice from the supply, for silver (R-VOY-37). */
export function Shop({ play }: { play: Play }) {
  const { seat, public: view } = play.view
  if (view.expansion?.type !== 'voyages') return null
  const { players, cards_bought: bought } = view.expansion.game
  const { silver } = players[seat]
  const isMyMain = view.phase.type === 'main' && view.phase.turn.active === seat
  // Each says what stands in the way, the one that lasts longest first.
  const reason = !isMyMain
    ? text.notNow
    : bought >= most
      ? text.noMore(most)
      : silver < price
        ? text.missing(price - silver)
        : null
  const empty = RESOURCE_VALUES.filter(resource => view.supply[resource] === 'none')
  const offered = movesIn(play.moves?.moves ?? []).flatMap(move =>
    move.type === 'buy_card' ? [move.resource] : []
  )
  return (
    <ul>
      <ActionRow
        picture={<SheetIcon name="voyages/silver" className="size-7" />}
        title={text.title}
        note={text.have(silver)}
      >
        <p className="text-sm text-muted-foreground">{text.about(price, most)}</p>
        {reason ? (
          <p className="text-sm">{reason}</p>
        ) : (
          <>
            {empty.length > 0 && <p className="text-sm">{text.empty(empty)}</p>}
            <div className="mt-2 grid grid-cols-5 gap-2">
              {RESOURCE_VALUES.map(resource => (
                <MoveButton
                  key={resource}
                  variant="secondary"
                  size="icon"
                  className="w-full"
                  aria-label={
                    empty.includes(resource) ? text.empty([resource]) : text.buy(resource, price)
                  }
                  move={offered.includes(resource) ? send({ type: 'buy_card', resource }) : null}
                  busy={play.busy}
                  onMove={play.send}
                >
                  <ResourceSign resource={resource} />
                </MoveButton>
              ))}
            </div>
          </>
        )}
      </ActionRow>
      <li className="flex flex-wrap gap-2 py-2.5 empty:hidden">
        <Overboard play={play} />
      </li>
    </ul>
  )
}
