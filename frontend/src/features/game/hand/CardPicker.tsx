import { useRef } from 'react'
import { MinusIcon } from 'lucide-react'
import { buttonVariants } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import { RESOURCE_VALUES, type CardKind, type ResourceCounts } from '@/lib/engine/contract'
import { CardPicture } from './art'
import { countOf, totalOf, withResource } from './resources'

interface CardPickerProps {
  /** Names the group: "Elige 4 cartas". On screen too when there is a `total`. */
  label: string
  /** The most of each resource: my hand, or 19 of each for an offer. */
  available: ResourceCounts
  value: ResourceCounts
  onChange: (value: ResourceCounts) => void
  /** Most cards in all. Shows "2 de 4". Without it only `available` limits. */
  total?: number
  /** Resources that cannot be chosen, such as those on the other side of a trade. */
  excluded?: CardKind[]
  /** The kinds of card of this game. */
  kinds?: readonly CardKind[]
  /** Hide "de 3" under the number when `available` is not a real hand. */
  hideAvailable?: boolean
  disabled?: boolean
  className?: string
}

/**
 * Choose cards by resource: tap a card to add one, tap the minus to take it back.
 * On a keyboard the arrows left and right change the resource, and up and down
 * (or + and -) the number. It keeps no state: the parent holds `value`.
 * Size: up to 26rem wide, about 13rem high. Large text takes more rows.
 */
export function CardPicker({
  label,
  available,
  value,
  onChange,
  total,
  excluded = [],
  kinds = RESOURCE_VALUES,
  hideAvailable = false,
  disabled = false,
  className,
}: CardPickerProps) {
  const text = t.hand.picker
  const group = useRef<HTMLDivElement>(null)
  const chosen = totalOf(value)
  const isFull = total !== undefined && chosen >= total

  const canAdd = (resource: CardKind) =>
    !disabled &&
    !isFull &&
    !excluded.includes(resource) &&
    countOf(value, resource) < countOf(available, resource)
  const canRemove = (resource: CardKind) => !disabled && countOf(value, resource) > 0
  const add = (resource: CardKind) => {
    if (canAdd(resource)) onChange(withResource(value, resource, 1))
  }
  const remove = (resource: CardKind) => {
    if (canRemove(resource)) onChange(withResource(value, resource, -1))
  }

  const handleKeyDown = (event: React.KeyboardEvent, index: number) => {
    const resource = kinds[index]
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key]
    if (step) {
      const next = (index + step + kinds.length) % kinds.length
      group.current?.querySelectorAll<HTMLElement>('[data-add]')[next]?.focus()
    } else if (event.key === 'ArrowUp' || event.key === '+') add(resource)
    else if (event.key === 'ArrowDown' || event.key === '-') remove(resource)
    else return
    event.preventDefault()
  }

  return (
    <div ref={group} role="group" aria-label={label} className={cn('max-w-104', className)}>
      {total !== undefined && (
        <p role="status" className="mb-3 flex justify-between gap-4">
          <span aria-hidden>{label}</span>
          <span className="sr-only">{text.chosenLabel(chosen, total)}</span>
          <span aria-hidden className={cn('font-bold', isFull && 'text-success')}>
            {text.chosen(chosen, total)}
          </span>
        </p>
      )}
      <ul className="grid grid-cols-[repeat(auto-fit,minmax(3.1rem,1fr))] gap-1.5 sm:gap-2">
        {kinds.map((resource, index) => {
          const count = countOf(value, resource)
          // aria-disabled and not disabled: a button that stops working keeps the focus.
          return (
            <li key={resource} className="flex flex-col items-center gap-1">
              <button
                type="button"
                data-add
                aria-disabled={!canAdd(resource)}
                aria-label={text.add(resource, count, countOf(available, resource))}
                onClick={() => add(resource)}
                onKeyDown={event => handleKeyDown(event, index)}
                className={cn(
                  'focus-ring block w-full max-w-[80px] rounded-md transition-[transform,opacity] duration-press ease-out',
                  'aria-disabled:cursor-default not-aria-disabled:active:-translate-y-0.5',
                  count === 0 && 'aria-disabled:opacity-45',
                  count > 0 && 'outline-gold outline-solid outline-3 focus-visible:outline-ring'
                )}
              >
                <CardPicture card={resource} />
              </button>
              <span aria-hidden className="text-sm tracking-tight">
                {t.game.resource[resource]}
              </span>
              <p aria-hidden className="leading-6 whitespace-nowrap">
                <span className={cn('text-lg font-bold', count === 0 && 'text-faint')}>
                  {count}
                </span>
                {!hideAvailable && (
                  <span className="text-xs text-muted-foreground">
                    {' '}
                    {text.available(countOf(available, resource))}
                  </span>
                )}
              </p>
              <button
                type="button"
                aria-disabled={!canRemove(resource)}
                aria-label={text.remove(resource)}
                onClick={() => remove(resource)}
                onKeyDown={event => handleKeyDown(event, index)}
                className={cn(
                  buttonVariants({ variant: 'outline', size: 'icon' }),
                  'aria-disabled:cursor-default aria-disabled:border-line aria-disabled:text-faint aria-disabled:hover:bg-transparent'
                )}
              >
                <MinusIcon aria-hidden />
              </button>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
