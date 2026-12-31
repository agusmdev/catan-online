import type { Dice, Die } from '@/lib/engine/contract'
import { t } from '@/i18n/es'
import { isSprite, sprite, type SpriteName } from '@/lib/art'
import { cn } from '@/lib/utils'

const PAINTS = ['ivory', 'red'] as const

/** One painted die. The browser takes the file that its screen needs. */
export function DieFace({ value, paint }: { value: Die; paint: (typeof PAINTS)[number] }) {
  const name = `dice/${paint}-${value}`
  return isSprite(name) && <SpriteFace name={name} />
}

/** The side of any die that is a sprite, as high as its parent. */
export function SpriteFace({ name }: { name: SpriteName }) {
  const { size, style } = sprite(name, '1x')
  const files = `image-set(url("${sprite(name, '1x').url}") 1x, url("${sprite(name, '2x').url}") 2x)`
  return (
    <span
      className="art block h-full"
      style={{ aspectRatio: `${size[0]} / ${size[1]}`, ...style, backgroundImage: files }}
    />
  )
}

interface DiceRollProps {
  /** Undefined before the roll. */
  values?: Dice
  className?: string
}

/**
 * The two dice and their sum. Seven is red: it wakes the robber. `--die` is their height. It is
 * in px: pictures do not grow with the text, so the text has the room.
 */
export function DiceRoll({ values, className }: DiceRollProps) {
  const sum = values && values[0] + values[1]
  return (
    <div
      role="img"
      aria-label={values ? t.design.parts.dice(...values) : t.design.parts.diceWaiting}
      className={cn('flex items-center gap-2 [--die:52px]', className)}
    >
      {PAINTS.map((paint, index) => {
        const value = values?.[index]
        return (
          <span key={paint} className="flex h-(--die) min-w-[calc(var(--die)*0.81)] shrink-0">
            {value ? (
              <DieFace value={value} paint={paint} />
            ) : (
              <span className="flex-1 rounded-md border-2 border-dashed border-line-strong" />
            )}
          </span>
        )
      })}
      {sum && (
        <span className={cn('min-w-9 text-center font-display text-3xl', sum === 7 && 'text-link')}>
          {sum}
        </span>
      )}
    </div>
  )
}
