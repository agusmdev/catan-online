import { useEffect, useRef, useState, type RefObject } from 'react'
import { isMeantFor, onceDrawn, SETTLE_MS } from '@/lib/settle'

/**
 * Props for a box, or one button, whose meaning changes under the finger. For half a second after
 * the new one was drawn it takes no press, and never one that began before that, by pointer or by
 * key. What counts is when the player pressed and what they could see then, so it protects as well
 * on a device that draws slowly.
 *
 * A sheet that a button in the box opens lies elsewhere in the page, but React brings its presses here
 * too. They are not for the box, whatever changes in it.
 *
 * @param shown What it means now.
 * @param atFirst What to say when it mounts: true when nothing was in its place before.
 * @param isSteady Whether a press is on something that did not change: see `useSteady`.
 */
export function usePressGuard(
  shown: string,
  atFirst = false,
  isSteady: (event: React.SyntheticEvent) => boolean = () => false
) {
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
  const isElsewhere = ({ currentTarget, target }: React.SyntheticEvent) =>
    !(currentTarget as Element).contains(target as Element)
  const press = (event: React.SyntheticEvent) => {
    if (isElsewhere(event)) return
    pressed.current = { on: isMeant(event) || isSteady(event) ? shown : null }
  }
  const settled = state.shown === shown && state.settled
  return {
    'aria-disabled': !settled || undefined,
    onPointerDownCapture: press,
    onKeyDownCapture: (event: React.KeyboardEvent) => {
      if (isElsewhere(event)) return
      if (event.key !== 'Enter' && event.key !== ' ') return
      // A key that stays down presses again and again, also what comes next.
      if (event.repeat) event.preventDefault()
      else press(event)
    },
    onClickCapture: (event: React.MouseEvent) => {
      if (isElsewhere(event)) return
      // A screen reader clicks without a press before it.
      const began = pressed.current ? pressed.current.on : shown
      pressed.current = null
      if (began === shown && isMeant(event)) return
      // Also when the change came between the press and the click.
      if (began !== null && isSteady(event)) return
      event.preventDefault()
      event.stopPropagation()
    },
  }
}

type Places = ReadonlyMap<Element, DOMRect>

/**
 * For a box with several buttons where only some change. A button with `data-steady` means the same in
 * every set, such as one that opens a panel: if it was there before the change, and the finger is where
 * it was, the press is for it and counts at once.
 *
 * @param shown The set of buttons in the box now.
 * @param covered Nobody can see them, so nothing was there before.
 */
export function useSteady(box: RefObject<HTMLElement | null>, shown: string, covered: boolean) {
  /** Where they stood when each set was drawn. `now` is null until then. */
  const places = useRef<{ before: Places; now: Places | null }>({ before: new Map(), now: null })
  useEffect(() => {
    const { before, now } = places.current
    places.current = { before: now ?? before, now: null }
    return onceDrawn(() => {
      const buttons = covered ? [] : (box.current?.querySelectorAll('[data-steady]:enabled') ?? [])
      places.current.now = new Map([...buttons].map(each => [each, each.getBoundingClientRect()]))
    })
  }, [box, shown, covered])

  return ({ target, nativeEvent: event }: React.SyntheticEvent) => {
    const button = target instanceof Element && target.closest('[data-steady]')
    const was = button && places.current.before.get(button)
    if (!was) return false
    // A key, or a click that a key or a screen reader made, is about the button and not about a place.
    if (!(event instanceof MouseEvent) || (event.type === 'click' && event.detail === 0))
      return true
    const { clientX: x, clientY: y } = event
    return x >= was.left && x <= was.right && y >= was.top && y <= was.bottom
  }
}
