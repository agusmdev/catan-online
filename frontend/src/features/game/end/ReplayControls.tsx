import {
  ChevronLeftIcon,
  ChevronRightIcon,
  PauseIcon,
  PlayIcon,
  RotateCcwIcon,
  SkipBackIcon,
  SkipForwardIcon,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/select'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type { Playback } from './usePlayback'

const text = t.end.replay

interface ReplayControlsProps {
  playback: Playback
  /** The name of who plays each turn. */
  nameOfTurn: (turn: number) => string
  className?: string
}

/** Play, step, speed and the way to any move or turn. As high in every state. */
export function ReplayControls({ playback, nameOfTurn, className }: ReplayControlsProps) {
  const { seq, lastSeq, turn, turnStarts, isPlaying, isAtEnd, speed, isWaiting } = playback
  const icon = { variant: 'ghost', size: 'icon' } as const
  return (
    <section
      aria-label={text.controls}
      className={cn('surface-table @container border-t border-line px-3 pt-1 pb-2', className)}
    >
      <input
        type="range"
        min={0}
        max={lastSeq}
        value={seq}
        aria-label={text.position}
        aria-valuetext={text.move(seq, lastSeq)}
        onChange={event => playback.goTo(event.target.valueAsNumber)}
        className="focus-ring block h-touch w-full cursor-pointer touch-pan-y rounded-sm accent-gold"
      />
      <div className="flex flex-wrap items-center justify-center gap-x-6 gap-y-2 @min-[44rem]:justify-between">
        <div className="flex flex-wrap items-center justify-center gap-2">
          <Button
            {...icon}
            aria-label={text.previousTurn}
            aria-keyshortcuts="PageUp"
            disabled={seq === 0}
            onClick={playback.previousTurn}
          >
            <SkipBackIcon aria-hidden />
          </Button>
          <Button
            {...icon}
            aria-label={text.previousMove}
            aria-keyshortcuts="ArrowLeft"
            disabled={seq === 0}
            onClick={() => playback.goTo(seq - 1)}
          >
            <ChevronLeftIcon aria-hidden />
          </Button>
          <Button
            size="icon"
            aria-label={isPlaying ? text.pause : isAtEnd ? text.again : text.play}
            aria-keyshortcuts="Space"
            onClick={playback.toggle}
            className="w-14"
          >
            {isPlaying ? (
              <PauseIcon aria-hidden />
            ) : isAtEnd ? (
              <RotateCcwIcon aria-hidden />
            ) : (
              <PlayIcon aria-hidden />
            )}
          </Button>
          <Button
            {...icon}
            aria-label={text.nextMove}
            aria-keyshortcuts="ArrowRight"
            disabled={isAtEnd}
            onClick={() => playback.goTo(seq + 1)}
          >
            <ChevronRightIcon aria-hidden />
          </Button>
          <Button
            {...icon}
            aria-label={text.nextTurn}
            aria-keyshortcuts="PageDown"
            disabled={isAtEnd}
            onClick={() => playback.goToTurn(turn + 1)}
          >
            <SkipForwardIcon aria-hidden />
          </Button>
          <Button
            variant="secondary"
            aria-label={text.speed(speed)}
            onClick={playback.changeSpeed}
            className="min-w-14 px-2"
          >
            {text.times(speed)}
          </Button>
        </div>
        <div className="flex min-w-0 flex-1 basis-64 flex-wrap items-center justify-between gap-x-3">
          <div className="min-w-40 flex-1">
            <Select
              aria-label={text.turn}
              value={turn}
              onChange={event => playback.goToTurn(Number(event.target.value))}
            >
              {turnStarts.map((_, number) => (
                <option key={number} value={number}>
                  {number === 0 ? text.start : text.turnOf(number, nameOfTurn(number))}
                </option>
              ))}
            </Select>
          </div>
          {/* As wide in every step. */}
          <span className="min-w-32 text-right text-sm text-muted-foreground">
            {isWaiting ? text.buffering : text.move(seq, lastSeq)}
          </span>
        </div>
      </div>
      <p className="mt-1 hidden text-xs text-muted-foreground @min-[44rem]:pointer-fine:block">
        {text.keys}
      </p>
    </section>
  )
}
