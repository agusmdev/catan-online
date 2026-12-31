import { cn } from '@/lib/utils'
import { SheetIcon } from '../hand/art'

/** One number of a player, with its sign, and its words for a screen reader. */
export function Stat({
  icon,
  value,
  label,
  award,
}: {
  icon: React.ReactNode
  value: number
  label: string
  /** The name of the award this number holds. */
  award?: string | false
}) {
  return (
    <span
      className={cn(
        'inline-flex h-6 items-center gap-0.5 rounded-sm text-sm',
        award && 'art border border-quill bg-gold px-1 font-bold text-ink @max-[13rem]:px-0.5'
      )}
    >
      {award && <SheetIcon name="host" className="size-3.5 @max-[13rem]:hidden" />}
      <span className={cn('*:size-4.5 @max-[13rem]:*:size-4', !award && 'text-muted-foreground')}>
        {icon}
      </span>
      <span aria-hidden>{value}</span>
      <span className="sr-only">
        {label}. {award && `${award}.`}
      </span>
    </span>
  )
}
