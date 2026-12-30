import { useState } from 'react'

/**
 * What the screen may speak of: the newest state, or the one before it while the dice still roll.
 * Otherwise the panels would say what was rolled before the dice show it.
 */
export function useTold<State>(newest: State, isThrowing: boolean): State {
  const [told, setTold] = useState(newest)
  if (!isThrowing && told !== newest) setTold(newest)
  return isThrowing ? told : newest
}
