import { cn } from '@/lib/utils'

interface ProgressProps {
  value: number
  max: number
  label: string
  className?: string
}

/** Progress towards a known number, such as points to win. */
function Progress({ value, max, label, className }: ProgressProps) {
  const share = Math.min(1, Math.max(0, value / max))
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuenow={value}
      aria-valuemin={0}
      aria-valuemax={max}
      className={cn('h-3 overflow-clip rounded-sm border border-line-strong bg-sunken', className)}
    >
      <div
        className="h-full origin-left bg-gold-ink transition-transform duration-ui ease-out"
        style={{ transform: `scaleX(${share})` }}
      />
    </div>
  )
}

interface TimerRingProps {
  /** Seconds left. The parent counts; the ring only draws. */
  seconds: number
  total: number
  label: string
  className?: string
}

const RADIUS = 20
const LENGTH = 2 * Math.PI * RADIUS
const URGENT_SECONDS = 10

/** The time left in a turn. In the last ten seconds the ring gets thicker and red. */
function TimerRing({ seconds, total, label, className }: TimerRingProps) {
  const urgent = seconds <= URGENT_SECONDS
  const left = Math.min(1, Math.max(0, seconds / total))
  return (
    <div
      role="timer"
      aria-label={label}
      className={cn('relative grid size-12 shrink-0 place-items-center', className)}
    >
      <svg aria-hidden viewBox="0 0 48 48" className="absolute inset-0 -rotate-90" fill="none">
        <circle cx="24" cy="24" r={RADIUS} className="stroke-line" strokeWidth="4" />
        <circle
          cx="24"
          cy="24"
          r={RADIUS}
          className={cn(
            'transition-[stroke-dashoffset] duration-1000 ease-linear',
            urgent ? 'stroke-link' : 'stroke-gold-ink'
          )}
          strokeWidth={urgent ? 6 : 4}
          strokeDasharray={LENGTH}
          strokeDashoffset={LENGTH * (1 - left)}
        />
      </svg>
      <span className={cn('text-lg font-bold', urgent && 'text-link')}>{seconds}</span>
    </div>
  )
}

export { Progress, TimerRing }
