import { DieFace, SpriteFace } from '@/components/DiceRoll'
import { t } from '@/i18n/es'
import type { OwnDie } from '@/features/expansions/parts'
import type { Dice } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'

/** How each die came to rest. */
const REST = ['-rotate-9', 'rotate-14 translate-y-1'] as const
const PAINTS = ['ivory', 'red'] as const

/** The dice where they fell, with their sum. Seven is red: it wakes the robber. */
export function LooseDice({
  values,
  own,
  className,
}: {
  values?: Dice
  /** The die of an expansion that was rolled with them. */
  own?: OwnDie | null
  className?: string
}) {
  if (!values) return null
  const sum = values[0] + values[1]
  return (
    <div
      data-table="dice"
      role="img"
      aria-label={`${t.design.parts.dice(...values)}${own ? `. ${own.name}` : ''}`}
      className={cn('flex items-center gap-2.5 [--die:34px]', className)}
    >
      {PAINTS.map((paint, index) => (
        <span
          key={paint}
          className={cn('h-(--die) drop-shadow-[0_6px_4px_rgb(8_4_2/0.65)]', REST[index])}
        >
          <DieFace value={values[index]} paint={paint} />
        </span>
      ))}
      <span
        className={cn(
          'surface-table t3-oak grid h-10 min-w-10 place-items-center px-1.5 font-display text-2xl',
          sum === 7 && 'text-link'
        )}
      >
        {sum}
      </span>
      {own && (
        <span className="h-(--die) -rotate-6 drop-shadow-[0_6px_4px_rgb(8_4_2/0.65)]">
          <SpriteFace name={own.sprite} />
        </span>
      )}
    </div>
  )
}
