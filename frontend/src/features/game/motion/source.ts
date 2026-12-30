import { createContext, useContext, useEffect, useEffectEvent } from 'react'
import type { GameStep } from '@/lib/socket/hooks'

/** Shows a step, and resolves when it can be understood. */
type Show = (step: GameStep) => Promise<void>

/** The steps of a game that does not come from the socket: the lesson, and a page for developers. */
export class LocalSteps {
  private listeners = new Set<Show>()

  listen = (show: Show) => {
    this.listeners.add(show)
    return () => void this.listeners.delete(show)
  }

  /**
   * As a message of the socket: call it right before the new state goes on screen. Resolves when a
   * viewer can understand what it shows, or no longer waits for it.
   */
  send = async (step: GameStep): Promise<void> => {
    await Promise.all([...this.listeners].map(show => show(step)))
  }
}

export const LocalStepsContext = createContext<LocalSteps | null>(null)

export function useLocalSteps(show: Show) {
  const steps = useContext(LocalStepsContext)
  const latest = useEffectEvent(show)
  useEffect(() => steps?.listen(step => latest(step)), [steps])
}
