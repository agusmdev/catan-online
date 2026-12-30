import type { DiscNumber } from '@/lib/engine/contract'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'

/** The picture of assets/src3d/dice/numbers.py, with the numbers that lie on the tokens of the table. */
const PICTURE = '/assets3d/art/numbers.webp'
const ORDER: DiscNumber[] = [2, 3, 4, 5, 6, 8, 9, 10, 11, 12]
const COLUMNS = 4
const ROWS = 3

/**
 * The number of a hex as the round token of the 3D table, for panels and help: bone in a ring of
 * brass, with a dot for each way to roll it. Six and eight are red and have the most.
 */
export function NumberToken({ value, className }: { value: DiscNumber; className?: string }) {
  const index = ORDER.indexOf(value)
  const across = ((index % COLUMNS) / (COLUMNS - 1)) * 100
  const down = (Math.floor(index / COLUMNS) / (ROWS - 1)) * 100
  return (
    <span
      role="img"
      aria-label={t.design.parts.disc(value)}
      className={cn(
        'art inline-block size-11 shrink-0 rounded-full border-2 border-[#8a5f22] bg-[radial-gradient(circle_at_38%_30%,#fffaea,#f3e6c4_62%,#dcc592)] p-px shadow-[0_0_0_1px_#3a2512,inset_0_0_0_1px_#e3bd6a,0_2px_3px_rgb(8_4_2/0.45)]',
        className
      )}
    >
      <span
        className="block size-full rounded-full"
        style={{
          backgroundImage: `url(${PICTURE})`,
          backgroundSize: `${COLUMNS * 100}% ${ROWS * 100}%`,
          backgroundPosition: `${across}% ${down}%`,
        }}
      />
    </span>
  )
}
