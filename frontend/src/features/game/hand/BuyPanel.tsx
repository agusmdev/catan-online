import { useState } from 'react'
import { GameIcon } from '@/components/GameIcon'
import { ResourceChip } from '@/components/ResourceChip'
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
import { cn } from '@/lib/utils'
import {
  RESOURCE_VALUES,
  type LegalMoves,
  type MoveBuyDevelopment,
  type SeatView,
} from '@/lib/engine/contract'
import { NewsLine } from '../news'
import { ActionRow } from './ActionRow'
import { buyingBlocked, buyOptions, type BuyOption, type PlacedItem } from './hand-state'

interface BuyPanelProps {
  view: SeatView
  /** Null while the engine has not answered: nothing can be bought. */
  legal: LegalMoves | null
  /** The piece whose place the player is choosing on the board. */
  placing?: PlacedItem | null
  /** A move is on its way: every button waits. */
  busy?: boolean
  /** Start choosing a place on the board. The move, or giving up, comes from the board. */
  onPlace: (item: PlacedItem) => void
  onMove: (move: MoveBuyDevelopment) => void
  className?: string
}

function Cost({ option }: { option: BuyOption }) {
  if (option.price) return <p className="text-sm">{option.price}</p>
  return (
    <div className="flex flex-wrap gap-x-1">
      {RESOURCE_VALUES.filter(resource => option.cost[resource] > 0).map(resource => (
        <ResourceChip
          key={resource}
          resource={resource}
          count={option.cost[resource]}
          missing={option.missing[resource] > 0}
        />
      ))}
    </div>
  )
}

/**
 * Road, settlement, city and development card: cost, what I lack, how many are left.
 * Size: at least 18rem wide, about 22rem high. Made for a sheet or a side panel.
 */
export function BuyPanel({
  view,
  legal,
  placing = null,
  busy = false,
  onPlace,
  onMove,
  className,
}: BuyPanelProps) {
  const text = t.hand.buy
  const [isConfirming, setIsConfirming] = useState(false)
  const options = buyOptions(view, legal)
  const blocked = buyingBlocked(view)
  const development = options.find(({ item }) => item === 'development')
  // The time ran out with the question open: forget it, or it would open again next turn.
  if (isConfirming && !development?.possible) setIsConfirming(false)

  return (
    <section aria-label={text.title} className={className}>
      {blocked && <p className="text-sm text-muted-foreground">{blocked}</p>}
      <ul className="divide-y divide-line">
        {options.map(option => {
          const { item, possible, name, action, actionName, note, reason } = option
          const isPlacing = placing === item
          return (
            <ActionRow
              key={item}
              picture={
                option.icon ? (
                  <option.icon className="size-7" />
                ) : (
                  <GameIcon name={option.item} className="size-7" />
                )
              }
              title={name}
              note={note}
              action={
                <Button
                  variant="secondary"
                  className="px-3"
                  disabled={busy || !possible || isPlacing}
                  aria-label={actionName}
                  onClick={() => {
                    if (item === 'development') setIsConfirming(true)
                    else onPlace(item)
                  }}
                >
                  {action}
                </Button>
              }
            >
              <Cost option={option} />
              {(isPlacing || reason) && (
                <p
                  role={isPlacing ? 'status' : undefined}
                  className={cn('text-sm', isPlacing ? 'text-info' : 'text-muted-foreground')}
                >
                  {isPlacing ? text.choosing : reason}
                </p>
              )}
            </ActionRow>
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
    </section>
  )
}
