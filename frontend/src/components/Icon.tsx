import { iconUrl, type IconName } from '@/lib/art'
import { cn } from '@/lib/utils'

/**
 * One of our own icons, in the colour of the text around it. Decorative: the text or the label
 * next to it says the word. For a sign that is not in `IconName` (a cross, an arrow), use Lucide.
 */
export function Icon({ name, className }: { name: IconName; className?: string }) {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className={cn('size-5 shrink-0', className)}>
      <use href={iconUrl(name)} />
    </svg>
  )
}
