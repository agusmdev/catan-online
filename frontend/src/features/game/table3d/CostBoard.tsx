import { useState } from 'react'
import { PaintedIcon } from '@/components/PaintedPicture'
import { GameIcon } from '@/components/GameIcon'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import type { LegalMoves, MoveBuyDevelopment, SeatView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { NewsLine } from '../news'
import { countOf, kindsIn } from '../hand/resources'
import { buyingBlocked, buyOptions, type BuyOption, type PlacedItem } from '../hand/hand-state'

interface CostBoardProps {
  view: SeatView
  legal: LegalMoves | null
  placing: PlacedItem | null
  busy: boolean
  /** Start choosing a place on the board. The move, or giving up, comes from the board. */
  onPlace: (item: PlacedItem) => void
  onMove: (move: MoveBuyDevelopment) => void
}

/** What it costs, one sign for each card. A card that I lack is pale and has a cross over it. */
export function Price({
  option: { cost, price, missing },
}: {
  option: Pick<BuyOption, 'cost' | 'price' | 'missing'>
}) {
  if (price) return <span className="text-sm">{price}</span>
  return (
    <span aria-hidden className="flex flex-wrap gap-[3px]">
      {kindsIn(cost).flatMap(resource =>
        Array.from({ length: countOf(cost, resource) }, (_, index) => {
          const isMissing = index >= countOf(cost, resource) - countOf(missing, resource)
          return (
            <span
              key={`${resource}${index}`}
              className={cn(
                'relative grid h-[26px] w-[20px] place-items-center rounded-[3px] border bg-parchment',
                isMissing ? 'border-dashed border-line-strong bg-transparent' : 'border-ink'
              )}
            >
              <GameIcon
                name={resource}
                className={cn('size-[17px]', isMissing && 'opacity-55 grayscale-50')}
              />
              {isMissing && (
                <svg viewBox="0 0 10 10" className="absolute -right-1 -bottom-1 size-[11px]">
                  <path d="m1.5 1.5 7 7m0-7-7 7" className="stroke-background" strokeWidth="4" />
                  <path d="m1.5 1.5 7 7m0-7-7 7" className="stroke-link" strokeWidth="2.2" />
                </svg>
              )}
            </span>
          )
        })
      )}
    </span>
  )
}

/** The small board with the prices that lies at everybody's place, with a button for each. */
export function CostBoard({ view, legal, placing, busy, onPlace, onMove }: CostBoardProps) {
  const text = t.hand.buy
  const [isConfirming, setIsConfirming] = useState(false)
  const options = buyOptions(view, legal)
  const blocked = buyingBlocked(view)
  const development = options.find(({ item }) => item === 'development')
  // The time ran out with the question open: forget it, or it would open again next turn.
  if (isConfirming && !development?.possible) setIsConfirming(false)

  return (
    <>
      {blocked && <p className="text-sm text-muted-foreground">{blocked}</p>}
      <ul className="-mt-1 divide-y divide-line">
        {options.map(option => {
          const { item, possible, name, action, actionName, reason, cost, price } = option
          const isPlacing = placing === item
          const note = isPlacing ? text.choosing : reason
          // The crosses on the price say what is missing. Any other reason needs its words.
          const isShown = isPlacing || (reason && Object.values(option.missing).every(n => !n))
          return (
            <li key={item} className="flex min-h-14 items-center gap-2 py-1.5">
              {option.icon ? (
                <option.icon painted className="size-[34px] shrink-0" />
              ) : (
                <PaintedIcon name={option.item} className="size-[34px]" />
              )}
              <div className="min-w-0 flex-1">
                <p className="flex flex-wrap items-baseline gap-x-1.5 leading-5">
                  <span className="font-bold">
                    {item === 'development' ? t.game.screen.card : name}
                  </span>
                  {option.note && (
                    <span className="text-sm text-muted-foreground">{option.note}</span>
                  )}
                </p>
                <Price option={option} />
                <span className="sr-only">
                  {!price && text.cost(cost)} {!isShown && note}
                </span>
                {isShown && (
                  <p
                    role={isPlacing ? 'status' : undefined}
                    className={cn(
                      'text-sm leading-4.5',
                      isPlacing ? 'text-info' : 'text-muted-foreground'
                    )}
                  >
                    {note}
                  </p>
                )}
              </div>
              <Button
                variant="secondary"
                className={cn('px-2.5', possible && !isPlacing && 'border-gold-ink')}
                disabled={busy || !possible || isPlacing}
                aria-label={actionName}
                onClick={() => {
                  if (item === 'development') setIsConfirming(true)
                  else onPlace(item)
                }}
              >
                {action}
              </Button>
            </li>
          )
        })}
      </ul>

      <AlertDialog open={isConfirming} onOpenChange={setIsConfirming}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{text.confirm.title}</AlertDialogTitle>
            <AlertDialogDescription>
              {development && text.confirm.description(development.cost)}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <NewsLine />
          <AlertDialogFooter>
            <AlertDialogCancel>{text.cancel}</AlertDialogCancel>
            <AlertDialogAction disabled={busy} onClick={() => onMove({ type: 'buy_development' })}>
              {text.action.development}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  )
}
