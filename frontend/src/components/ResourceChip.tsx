import { XIcon } from 'lucide-react'
import type { CardKind } from '@/lib/engine/contract'
import { GameIcon } from '@/components/GameIcon'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'

/** The pigment of each kind of card, for a field with its sign on it. */
export const RESOURCE_FILL: Record<CardKind, string> = {
  wood: 'bg-wood text-on-wood',
  brick: 'bg-brick text-on-brick',
  wool: 'bg-wool text-on-wool',
  wheat: 'bg-wheat text-on-wheat',
  ore: 'bg-ore text-on-ore',
  // The signs of the goods have their own colours: on vellum, as on their cards.
  tile: 'bg-parchment text-ink',
  ale: 'bg-parchment text-ink',
  steel: 'bg-parchment text-ink',
}

interface ResourceChipProps {
  resource: CardKind
  count: number
  /** The player does not have enough: the number is red, with a cross. */
  missing?: boolean
  className?: string
}

/** A quantity of one resource, for costs, offers and the log. Never only the colour. */
export function ResourceChip({ resource, count, missing = false, className }: ResourceChipProps) {
  const text = t.game.resources({ [resource]: count }) || t.design.parts.none(resource)
  return (
    <span
      role="img"
      aria-label={missing ? t.design.parts.missing(text) : text}
      className={cn(
        'inline-flex min-h-8 shrink-0 items-center gap-1.5 rounded-sm pr-1.5 text-base font-bold',
        count === 0 && 'text-faint',
        missing && 'text-link',
        className
      )}
    >
      <span
        className={cn(
          'grid size-7 place-items-center rounded-sm border-[1.5px] border-quill bg-parchment',
          count === 0 && 'opacity-45'
        )}
      >
        <GameIcon name={resource} className="size-5.5" />
      </span>
      {count}
      {missing && <XIcon aria-hidden strokeWidth={3} className="-ml-1 size-4" />}
    </span>
  )
}
