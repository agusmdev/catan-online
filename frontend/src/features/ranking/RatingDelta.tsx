import { ArrowDownIcon, ArrowUpIcon, EqualIcon } from 'lucide-react'
import { t } from '@/i18n/es'
import { number } from '@/i18n/format'
import { cn } from '@/lib/utils'
import type { RatingChange } from '@/types/ranking'

const text = t.ranking.change

/** How much a rating went up or down: an arrow, a number and a colour. */
export function RatingDelta({ change, className }: { change: RatingChange; className?: string }) {
  const points = change.after - change.before
  const size = Math.abs(points)
  const [Arrow, label, colour] =
    points > 0
      ? [ArrowUpIcon, text.up(size), 'text-success']
      : points < 0
        ? [ArrowDownIcon, text.down(size), 'text-link']
        : [EqualIcon, text.same, 'text-muted-foreground']
  return (
    <span className={cn('inline-flex items-center gap-0.5 font-bold', colour, className)}>
      <Arrow aria-hidden className="size-[1em] shrink-0" strokeWidth={3} />
      <span className="sr-only">{label}</span>
      {points !== 0 && <span aria-hidden>{number(size)}</span>}
    </span>
  )
}
