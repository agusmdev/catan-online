import { RESOURCE_FILL } from '@/components/ResourceChip'
import { GameIcon } from '@/components/GameIcon'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import {
  RESOURCE_VALUES,
  type CardKind,
  type SupplyLevels,
  type TradeRates,
} from '@/lib/engine/contract'
import { tilesFor } from '../trade/ResourceTiles'
import { bestRate, levelOf, ratesOf } from './resources'

interface SupplyPanelProps {
  supply: SupplyLevels
  /** Mine. Leave out for a spectator. */
  rates?: TradeRates
  /** Cards left in the development deck, or null in a game without one. */
  deckCards: number | null
  kinds?: readonly CardKind[]
  className?: string
}

/**
 * The bank: how much is left of each resource, as far as anyone may know, and my
 * best rate. Its columns line up with `ResourceHand`.
 * Size: up to 26rem wide, about 7rem high. Large text takes more rows.
 */
export function SupplyPanel({
  supply,
  rates,
  deckCards,
  kinds = RESOURCE_VALUES,
  className,
}: SupplyPanelProps) {
  const text = t.hand.bank
  return (
    <section aria-label={text.title} className={cn('max-w-104', className)}>
      <ul className={cn('grid gap-1.5 pr-1.5 sm:gap-2', tilesFor(kinds))}>
        {kinds.map(resource => {
          const level = levelOf(supply, resource)
          const best = rates && bestRate(rates, resource)
          return (
            <li key={resource} className="flex flex-col items-center gap-0.5 text-center">
              <span className="sr-only">
                {text.levelOf(resource, level)} {rates && text.rateOf(ratesOf(rates, resource))}
              </span>
              <span
                aria-hidden
                className={cn(
                  'art grid size-8 place-items-center rounded-sm border-[1.5px] border-quill',
                  RESOURCE_FILL[resource],
                  level === 'none' && 'opacity-45'
                )}
              >
                <GameIcon name={resource} />
              </span>
              <span
                aria-hidden
                className={cn(
                  'text-xs whitespace-nowrap',
                  level === 'two_or_more' ? 'text-muted-foreground' : 'font-bold text-link'
                )}
              >
                {text.level[level]}
              </span>
              {best && (
                <span
                  aria-hidden
                  className={cn(
                    'text-sm',
                    best < 4 ? 'font-bold text-success' : 'text-muted-foreground'
                  )}
                >
                  {text.rate(best)}
                </span>
              )}
            </li>
          )
        })}
      </ul>
      <p className="mt-2 text-sm text-muted-foreground">
        {rates && text.legend} {deckCards !== null && text.deck(deckCards)}
      </p>
    </section>
  )
}
