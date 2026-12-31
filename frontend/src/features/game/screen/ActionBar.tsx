import { useRef } from 'react'
import { t } from '@/i18n/es'
import { usePressGuard, useSteady } from '../settle'

interface ActionBarProps {
  /** Which buttons these are. It changes when one of them appears, goes, moves or means another thing. */
  shows: string
  /** A sheet lies over the bar. */
  covered: boolean
  children: React.ReactNode
}

/**
 * The bar near the thumb. What it offers changes in the place where the finger already is: the dice
 * become the end of the turn, a sheet closes over it. So for half a second after a change it takes no
 * press, and never one that began before it, by pointer or by key. A new button in the bar needs
 * nothing of its own, only its name in `shows`. One that opens a panel is the same in every set, so it
 * has `data-steady` and takes a press all the time: the rules arrive just when a player opens a game.
 */
export function ActionBar({ shows, covered, children }: ActionBarProps) {
  const box = useRef<HTMLDivElement>(null)
  const shown = covered ? `${shows} covered` : shows
  const guard = usePressGuard(shown, true, useSteady(box, shown, covered))
  return (
    <div
      ref={box}
      role="group"
      // Where the focus rests when what had it is gone: see keyboard/FocusKeeper.
      tabIndex={-1}
      data-focus-home
      aria-label={t.game.screen.actions.label}
      {...guard}
      className="surface-table focus-ring -outline-offset-2 sticky bottom-0 z-hud flex shrink-0 flex-wrap gap-2 px-2 pt-2 pb-[max(0.5rem,env(safe-area-inset-bottom))] @min-[40rem]:px-3 @min-[40rem]:pb-4"
    >
      {children}
    </div>
  )
}
