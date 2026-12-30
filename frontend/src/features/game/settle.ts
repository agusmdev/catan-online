import { useEffect, useRef, useState } from 'react'
import { isMeantFor, onceDrawn, SETTLE_MS } from '@/lib/settle'

/**
 * Props for a box, or one button, whose meaning changes under the finger. For half a second after
 * the new one was drawn it takes no press, and never one that began before that, by pointer or by
 * key. What counts is when the player pressed and what they could see then, so it protects as well
 * on a device that draws slowly.
 *
 * @param shown What it means now.
 * @param atFirst What to say when it mounts: true when nothing was in its place before.
 */
export function usePressGuard(shown: string, atFirst = false) {
  // For what a screen reader says. The presses are judged by `screen`.
  const [state, setState] = useState({ shown, settled: atFirst })
  // While rendering, so that not even the first moment of something new counts as settled.
  if (state.shown !== shown) setState({ shown, settled: false })
  /** Since when it is on screen: never, until it was drawn. */
  const screen = useRef({ shown, since: atFirst ? -Infinity : Infinity })
  /** What the finger or the key went down on. Null for something the player could not mean yet. */
  const pressed = useRef<{ on: string | null } | null>(null)

  useEffect(() => {
    if (screen.current.shown === shown && screen.current.since === -Infinity) return
    screen.current = { shown, since: Infinity }
    let timer: ReturnType<typeof setTimeout> | undefined
    const stop = onceDrawn(drawnAt => {
      screen.current = { shown, since: drawnAt }
      timer = setTimeout(() => setState({ shown, settled: true }), SETTLE_MS)
    })
    return () => {
      stop()
      clearTimeout(timer)
    }
  }, [shown])

  const isMeant = (event: React.SyntheticEvent) =>
    screen.current.shown === shown && isMeantFor(event, screen.current.since)
  const press = (event: React.SyntheticEvent) => {
    pressed.current = { on: isMeant(event) ? shown : null }
  }
  const settled = state.shown === shown && state.settled
  return {
    'aria-disabled': !settled || undefined,
    onPointerDownCapture: press,
    onKeyDownCapture: (event: React.KeyboardEvent) => {
      if (event.key !== 'Enter' && event.key !== ' ') return
      // A key that stays down presses again and again, also what comes next.
      if (event.repeat) event.preventDefault()
      else press(event)
    },
    onClickCapture: (event: React.MouseEvent) => {
      // A screen reader clicks without a press before it.
      const began = pressed.current ? pressed.current.on : shown
      pressed.current = null
      if (began === shown && isMeant(event)) return
      event.preventDefault()
      event.stopPropagation()
    },
  }
}
