import { cn } from '@/lib/utils'
import { painting } from '@/lib/painting'

/** More would be a black bar: the number next to them says how many. */
const MOST = 7

/** Cards that somebody else holds, from behind. Decorative: a number goes next to it. */
export function CardBacks({
  kind,
  count,
  className,
}: {
  kind: 'resource' | 'development'
  count: number
  className?: string
}) {
  const shown = Math.min(count, MOST)
  const middle = (shown - 1) / 2
  return (
    <span aria-hidden className={cn('flex h-[30px] items-end pl-[2px]', className)}>
      {Array.from({ length: shown }, (_, index) => (
        <img
          key={index}
          {...painting(`cards/back-${kind}`, 210)}
          sizes="19px"
          alt=""
          className="art -ml-[12px] h-[28px] w-auto rounded-[2px] shadow-chip first:ml-0"
          style={{
            transform: `translateY(${Math.abs(index - middle)}px) rotate(${(index - middle) * 4}deg)`,
          }}
        />
      ))}
      {count === 0 && (
        <span className="h-[28px] w-[19px] rounded-[2px] border border-dashed border-line-strong" />
      )}
    </span>
  )
}
