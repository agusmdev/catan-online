import { PauseIcon } from 'lucide-react'
import { t } from '@/i18n/es'
import type { Who } from '@/i18n/es/status'
import { cn } from '@/lib/utils'
import type { Seat } from '@/lib/engine/contract'
import { SheetIcon } from '../hand/art'
import { clockText, useSeatCountdown, type ArrivedClocks } from './clocks'

interface ClockBadgeProps {
  seat: Seat
  who: Who
  clocks: ArrivedClocks
  /** The large one of the turn bar. */
  large?: boolean
}

/**
 * The time a player has left. Near the end it fills with colour and gets bolder,
 * without movement. Nothing at all in a game with no timer.
 */
export function ClockBadge({ seat, who, clocks, large = false }: ClockBadgeProps) {
  const countdown = useSeatCountdown(clocks, seat)
  if (!countdown) return null
  const { seconds, paused, isEnding } = countdown
  const spoken = t.status.clock.spoken(seconds)
  const iconSize = large ? 'size-4.5' : 'size-3.5'
  return (
    <span
      role="timer"
      aria-label={
        paused ? t.status.clock.pausedLabel(who, spoken) : t.status.clock.label(who, spoken)
      }
      className={cn(
        'inline-flex shrink-0 items-center gap-1 rounded-full border',
        large ? 'h-9 px-3 text-lg font-bold' : 'h-6 px-1.5 text-sm',
        paused && 'border-dashed border-line-strong text-muted-foreground',
        !paused && !isEnding && 'border-line-strong',
        isEnding && 'border-link bg-link font-bold text-background'
      )}
    >
      {paused ? (
        <PauseIcon aria-hidden className={iconSize} />
      ) : (
        <SheetIcon name="timer" className={iconSize} />
      )}
      {clockText(seconds)}
    </span>
  )
}
