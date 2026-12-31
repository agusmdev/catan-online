import { useRef } from 'react'
import { MinusIcon } from 'lucide-react'
import { GameIcon } from '@/components/GameIcon'
import { RESOURCE_FILL } from '@/components/ResourceChip'
import { buttonVariants } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { RESOURCE_VALUES, type CardKind, type ResourceCounts } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { countOf, totalOf, withResource } from '../hand/resources'

/** The sign of a resource, in its colour. */
export function ResourceSign({ resource, className }: { resource: CardKind; className?: string }) {
  return (
    <span
      aria-hidden
      className={cn(
        'art grid size-7 shrink-0 place-items-center rounded-sm border-[1.5px] border-quill',
        RESOURCE_FILL[resource],
        className
      )}
    >
      <GameIcon name={resource} />
    </span>
  )
}

export const tileClass =
  'focus-ring flex min-h-touch w-full flex-col items-center justify-center gap-0.5 rounded-md border border-line-strong bg-raised px-0.5 py-1.5 transition-[background-color,border-color,transform] duration-press ease-out'

/** The five resources in one row, or in more when large text needs it. */
const fiveTiles = 'grid-cols-[repeat(auto-fit,minmax(3.1rem,1fr))]'
/** Eight kinds in two rows of four: six and two would leave the words no room. */
const eightTiles = 'grid-cols-[repeat(auto-fit,minmax(max(3.1rem,22%),1fr))]'
export const tilesFor = (kinds: readonly CardKind[]) => (kinds.length > 5 ? eightTiles : fiveTiles)

interface ResourceTilesProps {
  /** "Das" or "Recibes". */
  label: string
  value: ResourceCounts
  /** The most of each resource. */
  max: ResourceCounts
  /** Shown under each name: how many I hold. */
  held?: ResourceCounts
  onChange: (value: ResourceCounts) => void
  /** A tap on a resource that cannot grow: the parent says why. */
  onBlocked: (resource: CardKind) => void
  /** The kinds of card of this game. */
  kinds?: readonly CardKind[]
}

/**
 * One side of an offer: a tap adds a card, the minus takes it back. Arrows left and right change
 * the resource, up and down the number, as in `CardPicker`, in half its height.
 */
export function ResourceTiles({
  label,
  value,
  max,
  held,
  onChange,
  onBlocked,
  kinds = RESOURCE_VALUES,
}: ResourceTilesProps) {
  const group = useRef<HTMLDivElement>(null)
  const total = totalOf(value)
  const add = (resource: CardKind) =>
    countOf(value, resource) < countOf(max, resource)
      ? onChange(withResource(value, resource, 1))
      : onBlocked(resource)
  const remove = (resource: CardKind) => {
    if (countOf(value, resource) === 0) return
    onChange(withResource(value, resource, -1))
    // The last one is back: on a phone the row of the minus goes, and the keyboard goes on above it.
    if (total === 1) {
      const index = kinds.indexOf(resource)
      group.current?.querySelectorAll<HTMLElement>('[data-add]')[index]?.focus()
    }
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
    <div ref={group} role="group" aria-label={label} className="min-w-0">
      <p aria-hidden className="mb-1 font-bold">
        {label}
      </p>
      <ul className={cn('grid gap-1.5', tilesFor(kinds))}>
        {kinds.map((resource, index) => {
          const count = countOf(value, resource)
          const most = countOf(max, resource)
          const canAdd = count < most
          return (
            <li key={resource} className="grid gap-1">
              <button
                type="button"
                data-add
                aria-disabled={!canAdd}
                aria-label={t.hand.picker.add(resource, count, most)}
                onClick={() => add(resource)}
                onKeyDown={event => handleKeyDown(event, index)}
                className={cn(
                  tileClass,
                  canAdd && 'hover:border-foreground motion-safe:active:scale-[0.97]',
                  !canAdd && count === 0 && 'cursor-default border-line bg-transparent',
                  count > 0 && 'border-gold outline-2 -outline-offset-2 outline-gold outline-solid'
                )}
              >
                <span className="flex items-center gap-1">
                  <ResourceSign
                    resource={resource}
                    className={cn(!canAdd && count === 0 && 'opacity-45')}
                  />
                  {count > 0 && <span className="text-lg leading-none font-bold">{count}</span>}
                </span>
                <span
                  className={cn(
                    'text-xs tracking-tight',
                    !canAdd && count === 0 && 'text-muted-foreground'
                  )}
                >
                  {t.game.resource[resource]}
                </span>
                {held && (
                  <span className="text-xs text-muted-foreground">
                    {t.trade.supply.held(countOf(held, resource))}
                  </span>
                )}
              </button>
              <button
                type="button"
                aria-disabled={count === 0}
                aria-label={t.hand.picker.remove(resource)}
                onClick={() => remove(resource)}
                onKeyDown={event => handleKeyDown(event, index)}
                className={cn(
                  buttonVariants({ variant: 'ghost', size: 'icon' }),
                  // Both sides of an offer fit in the sheet of a phone until there is something to take back.
                  total === 0 && 'max-sm:portrait:hidden',
                  'w-full aria-disabled:cursor-default aria-disabled:text-faint aria-disabled:hover:bg-transparent'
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
