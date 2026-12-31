import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent } from '@/components/ui/sheet'
import type { Play } from '@/features/game/screen/table'
import { NewsLine } from '@/features/game/news'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'
import { RESOURCE_VALUES } from '@/lib/engine/contract'
import { find } from './moves'
import { dealsLeft, MOST, payOf, tableOf } from './rules'
import { Sign, WorkshopPicture, type SignName } from './signs'

const { act, panel } = t.caravanas

/** Beside the end of the turn: the deals of the fair, and the orders at the wagon. */
export function MainButtons({ play, className }: { play: Play; className?: string }) {
  const view = play.view.public
  if (tableOf(view, 'fair'))
    return (
      <Opens
        name={act.open.fair}
        title={act.titles.fair}
        icon="fair"
        play={play}
        className={className}
      >
        <FairDeals play={play} />
      </Opens>
    )
  if (tableOf(view, 'workshops'))
    return (
      <Opens
        name={act.open.workshops}
        title={act.titles.workshops}
        icon="wagon"
        play={play}
        className={className}
      >
        <WagonOrders play={play} />
      </Opens>
    )
  return null
}

/** A button of the bar with a sheet of its own, which leaves the island in view. */
function Opens({
  name,
  title,
  icon,
  play,
  className,
  children,
}: {
  name: string
  title: string
  icon: SignName
  play: Play
  className?: string
  children: React.ReactNode
}) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <Button
        variant="secondary"
        className={className}
        data-steady
        disabled={play.busy}
        onClick={() => setOpen(true)}
      >
        {/* In px, as the painted ones beside it. */}
        <Sign name={icon} className="size-[26px]" />
        {name}
      </Button>
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent
          note={<NewsLine className="px-4 pb-2 sm:px-6" />}
          title={title}
          className="max-h-[70dvh] md:mr-0 md:ml-auto md:max-h-dvh md:max-w-md md:rounded-r-none xl:max-w-[22rem]"
          overlayClassName="bg-transparent"
        >
          {children}
        </SheetContent>
      </Sheet>
    </>
  )
}

/** Sell and buy at today's prices (CF-FAIR-2, CF-FAIR-3). */
function FairDeals({ play: { view, moves, busy, send } }: { play: Play }) {
  const table = tableOf(view.public, 'fair')
  if (!table) return null
  const { prices, coins } = table
  const sales = find(moves, 'sell')
  const purchases = find(moves, 'buy')
  return (
    <>
      <p className="flex flex-wrap gap-x-4 font-bold">
        <span className="inline-flex items-center gap-1.5">
          <Sign name="coin" /> {panel.coins(coins[view.seat])}
        </span>
        <span role="status">{panel.deals(dealsLeft(view.public, view.seat))}</span>
      </p>
      <ul className="mt-1 divide-y divide-line">
        {RESOURCE_VALUES.map(resource => {
          const price = prices[resource]
          const isThis = ({ own }: { own: { resource: string } }) => own.resource === resource
          return (
            <li key={resource} className="flex flex-wrap items-center gap-2 py-2">
              <ResourceSign resource={resource} />
              <p className="min-w-14 flex-1 leading-tight">
                <span className="block font-bold">{t.game.resource[resource]}</span>
                <span className="text-sm text-muted-foreground">
                  {act.held(view.own.resources[resource])}
                </span>
              </p>
              <MoveButton
                variant="secondary"
                className="px-2.5"
                aria-label={act.sell(resource, price)}
                move={sales.find(isThis)?.move ?? null}
                terms={price}
                busy={busy}
                onMove={send}
              >
                {act.sellShort(price)}
              </MoveButton>
              <MoveButton
                variant="secondary"
                className="px-2.5"
                aria-label={act.buy(resource, price + 1)}
                move={purchases.find(isThis)?.move ?? null}
                terms={price}
                busy={busy}
                onMove={send}
              >
                {act.buyShort(price + 1)}
              </MoveButton>
            </li>
          )
        })}
      </ul>
    </>
  )
}

/** What the wagon carries, and the open orders where it stands (CF-SHOP-6). */
function WagonOrders({ play: { view, moves, busy, send } }: { play: Play }) {
  const table = tableOf(view.public, 'workshops')
  if (!table) return null
  const { load, strength } = table.wagons[view.seat]
  const here = find(moves, 'load_order')
  return (
    <div className="space-y-3">
      <p className="font-bold">{panel.strength(strength)}.</p>
      <section>
        <h3 className="font-bold">{panel.load}</h3>
        {load.length === 0 ? (
          <p>{panel.emptyWagon}.</p>
        ) : (
          <ul>
            {load.map(order => (
              <li key={`${order.origin} ${order.destination}`}>
                {panel.order(order.origin, order.destination, payOf(view.public, order))}
              </li>
            ))}
          </ul>
        )}
      </section>
      {here.length === 0 ? (
        <p className="text-muted-foreground">
          {load.length < MOST.load ? act.noOrderHere : act.wagonFull}
        </p>
      ) : (
        <ul className="divide-y divide-line">
          {here.map(({ own: { order }, move }) => (
            <li
              key={`${order.origin} ${order.destination}`}
              className="flex flex-wrap items-center gap-2 py-2"
            >
              <WorkshopPicture id={order.destination} />
              <p className="min-w-32 flex-1">
                {act.orderTo(order.destination, payOf(view.public, order))}
              </p>
              <MoveButton
                variant="secondary"
                aria-label={act.loadOrder(order.origin, order.destination)}
                move={move}
                busy={busy}
                onMove={send}
              >
                {act.load}
              </MoveButton>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
