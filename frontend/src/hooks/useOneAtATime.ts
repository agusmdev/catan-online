import { useCallback, useRef, useState } from 'react'

/**
 * For a button or a form that must not act twice: while `action` runs, another call does nothing.
 * If the action ends on another page, let it wait for `navigate`: the old page still takes taps
 * until the new one is here. The caller of `run` hears of no error, so show it in the action.
 */
export function useOneAtATime<Args extends unknown[]>(
  action: (...args: Args) => Promise<unknown>
): { run: (...args: Args) => Promise<void>; isRunning: boolean } {
  // The state shows it, a render later. The ref stops a second tap that comes before that.
  const running = useRef(false)
  const [isRunning, setIsRunning] = useState(false)
  const run = useCallback(
    async (...args: Args) => {
      if (running.current) return
      running.current = true
      setIsRunning(true)
      try {
        await action(...args)
      } catch {
        // Already on screen.
      } finally {
        running.current = false
        setIsRunning(false)
      }
    },
    [action]
  )
  return { run, isRunning }
}
