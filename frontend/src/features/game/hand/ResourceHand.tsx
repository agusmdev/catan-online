import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import { RESOURCE_VALUES, type CardKind, type ResourceCounts } from '@/lib/engine/contract'
import { CardPicture } from './art'
import { countOf } from './resources'

/** Cards drawn behind the first: a pile looks thicker, but the number tells how many. */
const depth = (count: number) => Math.max(0, Math.min(2, count - 1))

/**
 * My resource cards: one pile for each resource, always in the same place, with
 * its number. One card or twenty-five take the same room.
 * Size: as wide as its container, from 17rem to 26rem; 7rem high on a phone.
 */
export function ResourceHand({
  cards,
  kinds = RESOURCE_VALUES,
  className,
}: {
  cards: ResourceCounts
  kinds?: readonly CardKind[]
  className?: string
}) {
  return (
    <ul
      aria-label={t.hand.title}
      className={cn('grid max-w-104 min-w-68 grid-cols-5 gap-1.5 sm:gap-2 pt-2 pr-1.5', className)}
    >
      {kinds.map(resource => {
        const count = countOf(cards, resource)
        return (
          <li key={resource} data-card={resource} className="relative">
            <span className="sr-only">{t.hand.held(resource, count)}</span>
            <span aria-hidden className={cn('relative block', count === 0 && 'opacity-45')}>
              {/* The edges of the cards below: enough to read "a pile". */}
              {Array.from({ length: depth(count) }, (_, index) => (
                <span
                  key={index}
                  className="art absolute inset-0 rounded-md border-[1.5px] border-ink bg-desert"
                  style={{ transform: `translate(${(index + 1) * 3}px, ${(index + 1) * -3}px)` }}
                />
              ))}
              <CardPicture card={resource} className="relative" />
            </span>
            <span
              aria-hidden
              className={cn(
                'mt-0.5 block text-center text-sm tracking-tight',
                count === 0 && 'text-faint'
              )}
            >
              {t.game.resource[resource]}
            </span>
            {/* At the bottom: the sign of the card is in its top corner. */}
            <span
              aria-hidden
              className={cn(
                'surface-vellum absolute right-0 bottom-5 -mr-1.5 grid h-7 min-w-7 place-items-center rounded-full border-[1.5px] border-quill px-1 text-base font-bold',
                count === 0 && 'border-line-strong text-faint'
              )}
            >
              {count}
            </span>
          </li>
        )
      })}
    </ul>
  )
}
