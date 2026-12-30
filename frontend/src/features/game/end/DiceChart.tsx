import { t } from '@/i18n/es'
import { number } from '@/i18n/format'
import { cn } from '@/lib/utils'
import type { GameStatistics } from '@/types/finished-game'

const text = t.end.dice

/** Ways to roll a total with two dice, of 36. */
const ways = (total: number) => 6 - Math.abs(7 - total)
/** In px: a picture does not grow with the text. */
const HEIGHT = 144

/** How often each total came, next to how often it should. */
export function DiceChart({ dice }: { dice: GameStatistics['dice'] }) {
  const rolls = dice.reduce((sum, { count }) => sum + count, 0)
  const bars = dice.map(({ total, count }) => ({
    total,
    count,
    expected: (rolls * ways(total)) / 36,
  }))
  const most = Math.max(1, ...bars.flatMap(({ count, expected }) => [count, expected]))
  const height = (value: number) => (value / most) * HEIGHT

  return (
    <>
      <div className="relative overflow-x-auto">
        <ul className="grid min-w-68 grid-cols-11">
          {bars.map(({ total, count, expected }) => (
            <li key={total}>
              <span className="sr-only">
                {text.result(total, count, number(Math.round(expected * 10) / 10))}
              </span>
              <span aria-hidden className="block text-center">
                <span
                  className="relative flex flex-col items-center justify-end border-b-2 border-quill"
                  style={{ height: HEIGHT + 8 }}
                >
                  {count > 0 && (
                    <span
                      className="art block w-[68%] max-w-6 shrink-0 rounded-t-sm border border-b-0 border-quill bg-teal"
                      style={{ height: height(count) }}
                    />
                  )}
                  <span
                    className="absolute inset-x-0.5 h-[4px] rounded-xs border border-quill bg-gold"
                    style={{ bottom: height(expected) - 2 }}
                  />
                  {/* In the foot of the bar: over it, the number would seem to be the mark's. */}
                  <span
                    className={cn(
                      'absolute inset-x-0 bottom-0.5 text-sm font-bold',
                      count > 0 && 'text-ink'
                    )}
                  >
                    {count}
                  </span>
                </span>
                <span className="mt-1 block font-display text-xl">{total}</span>
              </span>
            </li>
          ))}
        </ul>
      </div>
      <p className="mt-2 flex items-center gap-2 text-sm text-muted-foreground">
        <span aria-hidden className="h-[4px] w-6 shrink-0 rounded-xs border border-quill bg-gold" />
        {text.expected}
      </p>
    </>
  )
}
