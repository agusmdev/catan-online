import { t } from '@/i18n/es'
import { number } from '@/i18n/format'
import { cn } from '@/lib/utils'

/** The first three carry a painted shield. The number says the place, the pigment only honours it. */
const SHIELD = new Map([
  [1, 'fill-gold text-ink'],
  [2, 'fill-ore text-on-ore'],
  [3, 'fill-brick text-on-brick'],
])

/** A place of the leaderboard. In rem, so the shield grows with its number. */
export function PlaceMark({ place, className }: { place: number; className?: string }) {
  const shield = SHIELD.get(place)
  return (
    <span
      className={cn(
        'relative grid h-12 min-w-10 shrink-0 place-items-center font-display text-2xl leading-none',
        place > 999 && 'text-xl',
        shield && 'art',
        shield,
        className
      )}
    >
      {shield && (
        <svg aria-hidden viewBox="0 0 40 48" className="absolute inset-0 m-auto h-full">
          <path
            d="M3 3h34v21c0 10.500-7 16.500-17 21C10 40.500 3 34.500 3 24Z"
            className="stroke-quill"
            strokeWidth="2"
            strokeLinejoin="round"
          />
          <path
            d="M7 7h26v17c0 8-5.200 12.800-13 16.600C12.200 36.800 7 32 7 24Z"
            fill="none"
            stroke="currentColor"
            strokeWidth="1"
            opacity="0.5"
          />
        </svg>
      )}
      <span className="sr-only">{t.ranking.place(place)}</span>
      <span aria-hidden className={cn('relative', shield && '-mt-1')}>
        {number(place)}
      </span>
    </span>
  )
}
