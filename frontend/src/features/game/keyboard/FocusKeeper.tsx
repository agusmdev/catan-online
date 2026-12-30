import { useEffect, useEffectEvent, useRef } from 'react'
import type { Game } from '@/lib/socket/machine'
import type { LiveGame } from '@/lib/socket/hooks'

/** Long enough for React, a closing sheet and usePlacing to put the focus somewhere themselves. */
const CHECK_MS = 100
/** How many of the last pressed controls may get the focus back. */
const REMEMBERED = 4

const HOME = '[data-focus-home]'
const PLACE = '[data-target][tabindex="0"]'
const CONTROL = ['button', 'a[href]', 'input', 'select', 'textarea', '[tabindex="0"]'].join()

const find = (selector: string, within: ParentNode = document) =>
  within.querySelector<HTMLElement>(selector)
const isUsable = (element: HTMLElement) =>
  element.isConnected && !element.matches(':disabled') && element.checkVisibility()
const firstUsable = (within: HTMLElement) =>
  [...within.querySelectorAll<HTMLElement>(CONTROL)].find(
    element => element.tabIndex >= 0 && isUsable(element)
  )
const hasDialog = () => find('[role="dialog"], [role="alertdialog"]') !== null

/** The main action is the last one of the bar. Whom to rob is a choice: begin with the first. */
function actionOf(bar: HTMLElement, isChoice: boolean) {
  if (isChoice) return firstUsable(bar)
  const main = [...bar.querySelectorAll<HTMLElement>('button')].at(-1)
  return main && isUsable(main) ? main : undefined
}

/**
 * Keeps a person at the keyboard in the game when what had the focus is disabled or goes away:
 *
 * 1. in a task that has just opened beside the hand, on its first control;
 * 2. when the rules ask for a piece, on the places of the board;
 * 3. else on the last thing they pressed, if it is still there;
 * 4. else on the main action;
 * 5. else on the action bar itself, with nothing to press. From there it goes on to what the game
 *    asks for as soon as it asks, and Tab leads to the answers of an offer.
 *
 * It never takes the focus from a control that works, and does nothing for a mouse or a finger.
 * Dialogs look after themselves: `useFocusReturn` in components/ui/dialog.
 */
export function FocusKeeper({ live, game }: { live: LiveGame; game: Game }) {
  const { view } = game
  const { phase, must_act } = view.public
  const isBusy = live.pending !== null || live.connection !== 'online'
  const isAsked = view.type === 'seat' && must_act.includes(view.seat) && game.outcome === null

  const usesKeys = useRef(false)
  const pressed = useRef<HTMLElement[]>([])
  const panelSeen = useRef<string | undefined>(undefined)

  const check = useEffectEvent(() => {
    // While a move is on its way everything waits, and the same button may come back.
    if (!usesKeys.current || isBusy || hasDialog()) return
    const bar = find(HOME)
    if (!bar) return
    const active = document.activeElement
    const isLost = !active || active === document.body || active.matches(':disabled')
    const isResting = active === bar

    const panel = find('[data-task-panel]')
    const isNewPanel = !!panel && panel.dataset.taskPanel !== panelSeen.current
    panelSeen.current = panel?.dataset.taskPanel
    if (panel && isNewPanel && (isLost || bar.contains(active))) {
      firstUsable(panel)?.focus()
      return
    }
    if (!isLost && !(isResting && isAsked)) return

    const asked = isAsked ? (find(PLACE) ?? undefined) : undefined
    const again = isLost ? pressed.current.find(isUsable) : undefined
    const action = isAsked ? actionOf(bar, phase.type === 'steal') : undefined
    const next = asked ?? again ?? action ?? bar
    if (next !== active) next.focus({ preventScroll: next === asked })
  })

  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  const checkSoon = useEffectEvent(() => {
    timer.current ??= setTimeout(() => {
      timer.current = undefined
      check()
    }, CHECK_MS)
  })

  useEffect(() => checkSoon(), [isBusy, isAsked, phase])

  useEffect(() => {
    const listening = new AbortController()
    const options = { signal: listening.signal, capture: true }
    window.addEventListener('keydown', () => (usesKeys.current = true), options)
    window.addEventListener('pointerdown', () => (usesKeys.current = false), options)
    window.addEventListener(
      'click',
      event => {
        // A key, or a screen reader that presses for the person.
        if (event.detail !== 0 || !event.isTrusted) return
        usesKeys.current = true
        const control = (event.target as Element).closest<HTMLElement>('button')
        if (!control || control.dataset.target) return
        pressed.current = [control, ...pressed.current.filter(other => other !== control)].slice(
          0,
          REMEMBERED
        )
      },
      options
    )
    // Removing or disabling what has the focus fires no event in every browser.
    const observer = new MutationObserver(() => checkSoon())
    observer.observe(document.body, {
      subtree: true,
      childList: true,
      attributeFilter: ['disabled'],
    })
    return () => {
      listening.abort()
      observer.disconnect()
      clearTimeout(timer.current)
      timer.current = undefined
    }
  }, [])

  return null
}
