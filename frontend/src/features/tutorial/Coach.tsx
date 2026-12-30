import { Link } from '@tanstack/react-router'
import { ChevronLeftIcon, XIcon } from 'lucide-react'
import { Button, buttonVariants } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { useAuth } from '@/contexts/AuthContext'
import { usePressGuard } from '@/features/game/settle'
import { t } from '@/i18n/es'

const text = t.tutorial

interface CoachProps {
  /** From 0. */
  index: number
  steps: number
  why: string
  /** Null when it is done and the next step is not here yet. */
  task: string | null
  /** The last move was not the one of the lesson: `why` says so. */
  isHint: boolean
  /** There is nothing to do but read. */
  isReading: boolean
  onBack: () => void
  /** Reads on, or skips what there is to do. */
  onNext: () => void
}

/** What the lesson says now, and the ways back, on and out. It takes the place of the turn bar. */
export function Coach({ index, steps, why, task, isHint, isReading, onBack, onNext }: CoachProps) {
  const { isAuthenticated } = useAuth()
  // The button means another thing in the next step: a double tap must not skip it.
  const guard = usePressGuard(`${index}`, true)
  const isLast = index === steps - 1
  return (
    <section
      aria-label={text.title}
      className="surface-vellum t3-sheet m-1 min-w-0 flex-1 px-2 pt-1 pb-2"
    >
      <div className="flex flex-wrap items-center gap-x-2">
        <Button
          variant="ghost"
          size="icon"
          aria-label={text.back}
          disabled={index === 0}
          onClick={onBack}
        >
          <ChevronLeftIcon aria-hidden />
        </Button>
        <div className="min-w-20 flex-1">
          <p className="text-sm text-muted-foreground">{text.step(index + 1, steps)}</p>
          <Progress
            value={index + 1}
            max={steps}
            label={text.step(index + 1, steps)}
            className="h-1.5"
          />
        </div>
        {!isLast && (
          <Button
            variant={isReading ? 'default' : 'ghost'}
            className="px-3"
            aria-label={isReading ? undefined : text.skipNamed}
            {...guard}
            onClick={onNext}
          >
            {isReading ? text.next : text.skip}
          </Button>
        )}
        <Link
          to={isAuthenticated ? '/home' : '/'}
          aria-label={text.leave}
          className={buttonVariants({ variant: 'ghost', size: 'icon' })}
        >
          <XIcon aria-hidden />
        </Link>
      </div>
      {/* The same height for every step, so that the board stays as it is. */}
      <div role="status" className="grid min-h-29 content-start gap-1 px-1 @min-[40rem]:min-h-14">
        <p className={isHint ? 'text-sm leading-snug text-info' : 'text-sm leading-snug'}>{why}</p>
        {task && <p className="leading-snug font-bold text-balance">{task}</p>}
      </div>
    </section>
  )
}
