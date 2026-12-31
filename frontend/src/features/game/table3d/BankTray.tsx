import { GameIcon } from '@/components/GameIcon'
import { t } from '@/i18n/es'
import {
  RESOURCE_VALUES,
  type CardKind,
  type SupplyLevel,
  type SupplyLevels,
  type TradeRates,
} from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { painting } from '@/lib/painting'
import { bestRate, levelOf, ratesOf } from '../hand/resources'

/** Cards under the top one. Nobody may know more than "two or more" (O-VIEW-3). */
const UNDER: Record<SupplyLevel, number> = { none: 0, one: 0, two_or_more: 3 }

function Pile({
  under,
  empty = false,
  children,
}: {
  under: number
  empty?: boolean
  children?: React.ReactNode
}) {
  if (empty) {
    return (
      <span className="block h-[42px] w-(--pile) rounded-[4px] border border-dashed border-line-strong" />
    )
  }
  return (
    <span className="relative block h-[42px] w-(--pile)">
      {Array.from({ length: under }, (_, index) => (
        <span
          key={index}
          className="absolute inset-0 rounded-[4px] border border-ink bg-desert"
          style={{ transform: `translateY(${(under - index) * 2}px)` }}
        />
      ))}
      <span className="art absolute inset-0 grid place-items-center overflow-clip rounded-[4px] border border-ink bg-parchment shadow-chip">
        {children}
      </span>
    </span>
  )
}

/** The bank: a pile for each resource with my best rate under it, and the development cards. */
export function BankTray({
  supply,
  rates,
  deckCards,
  kinds = RESOURCE_VALUES,
}: {
  supply: SupplyLevels
  /** Mine. Leave out for a spectator. */
  rates?: TradeRates
  /** Null in a game without development cards. */
  deckCards: number | null
  kinds?: readonly CardKind[]
}) {
  const text = t.hand.bank
  return (
    <section aria-label={text.title} data-bank="" className="relative">
      {/* A low tray: the piles stand out of it. */}
      <div aria-hidden className="surface-table t3-oak absolute! inset-x-0 bottom-0 h-9" />
      <ul
        className={cn(
          'relative flex justify-between pb-1.5',
          // With goods there are nine piles, and the tray is no wider.
          kinds.length > RESOURCE_VALUES.length ? 'px-1.5 [--pile:26px]' : 'px-2.5 [--pile:30px]'
        )}
      >
        {kinds.map(resource => {
          const level = levelOf(supply, resource)
          const best = rates && bestRate(rates, resource)
          return (
            <li
              key={resource}
              data-bank={resource}
              className="surface-table grid justify-items-center gap-1 bg-transparent"
            >
              <span className="sr-only">
                {text.levelOf(resource, level)} {rates && text.rateOf(ratesOf(rates, resource))}
              </span>
              <span aria-hidden>
                <Pile under={UNDER[level]} empty={level === 'none'}>
                  <GameIcon name={resource} className="size-[24px]" />
                </Pile>
              </span>
              <span
                aria-hidden
                className={cn(
                  'text-sm leading-4',
                  level !== 'two_or_more'
                    ? 'font-bold text-link'
                    : best && best < 4
                      ? 'font-bold text-success'
                      : 'text-muted-foreground'
                )}
              >
                {level === 'two_or_more' ? best && text.rate(best) : text.level[level]}
              </span>
            </li>
          )
        })}
        {deckCards !== null && (
          <li
            data-bank="deck"
            className="surface-table grid justify-items-center gap-1 bg-transparent"
          >
            <span className="sr-only">{text.deck(deckCards)}</span>
            <span aria-hidden>
              <Pile under={Math.min(3, deckCards - 1)} empty={deckCards === 0}>
                <img
                  {...painting('cards/back-development', 210)}
                  sizes="30px"
                  alt=""
                  className="size-full object-cover"
                />
              </Pile>
            </span>
            <span aria-hidden className="text-sm leading-4 text-muted-foreground">
              {deckCards}
            </span>
          </li>
        )}
      </ul>
    </section>
  )
}
