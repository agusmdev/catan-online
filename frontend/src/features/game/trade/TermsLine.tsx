import { ArrowLeftIcon, ArrowRightIcon } from 'lucide-react'
import { ResourceChip } from '@/components/ResourceChip'
import { t } from '@/i18n/es'
import { RESOURCE_VALUES, type ResourceCounts } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { NO_RESOURCES } from '../hand/resources'
import type { Terms } from './trade-state'

interface TermsLineProps {
  terms: Terms
  /** Cards the reader lacks to pay `give`. */
  missing?: ResourceCounts
  /** Whose side it is, for a reader who has none. */
  name?: string
  /** For what others offer me and what I answer: what I receive comes first, as they offered it. */
  receiveFirst?: boolean
  /** One low line, for the strip under the board. */
  tight?: boolean
  className?: string
}

function Side({
  title,
  cards,
  missing,
  tight,
}: {
  title: string
  cards: ResourceCounts
  missing: ResourceCounts
  tight: boolean
}) {
  const kinds = RESOURCE_VALUES.filter(resource => cards[resource] > 0)
  return (
    <div className={cn('min-w-0', tight && 'flex items-center gap-1')}>
      <p className={cn('shrink-0 text-sm font-bold', tight && 'text-xs')}>{title}</p>
      <div className={cn('flex min-h-8 items-center gap-x-1', !tight && 'flex-wrap')}>
        {kinds.length === 0 && <span className="text-sm font-bold">{t.trade.open}</span>}
        {kinds.map(resource => (
          <ResourceChip
            key={resource}
            resource={resource}
            count={cards[resource]}
            missing={missing[resource] > 0}
            className={cn(tight && 'gap-0.5 pr-0.5')}
          />
        ))}
      </div>
    </div>
  )
}

/** A trade read from one side. The arrow always goes from what I give to what I receive. */
export function TermsLine({
  terms: { give, receive },
  missing = NO_RESOURCES,
  name,
  receiveFirst = false,
  tight = false,
  className,
}: TermsLineProps) {
  const Arrow = receiveFirst ? ArrowLeftIcon : ArrowRightIcon
  const giving = (
    <Side
      title={name ? t.trade.gives(name) : t.trade.give}
      cards={give}
      missing={missing}
      tight={tight}
    />
  )
  const receiving = (
    <Side
      title={name ? t.trade.receives(name) : t.trade.receive}
      cards={receive}
      missing={NO_RESOURCES}
      tight={tight}
    />
  )
  return (
    <div
      className={cn(
        'flex min-w-0',
        tight ? 'flex-wrap items-center gap-x-1' : 'items-end gap-3',
        className
      )}
    >
      {receiveFirst ? receiving : giving}
      <Arrow
        aria-hidden
        className={cn('size-4 shrink-0 text-muted-foreground', !tight && 'mb-2 size-5')}
      />
      {receiveFirst ? giving : receiving}
    </div>
  )
}
