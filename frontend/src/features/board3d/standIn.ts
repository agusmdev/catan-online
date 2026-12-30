import { useCallback, useEffect, useRef, useState } from 'react'
import type { BoardProps } from '@/features/board/Board'

/** Whoever has to act waits this long for the 3D table, in ms. Then the flat board takes its place. */
const PATIENCE = 4000
/** The table comes back when nothing happened on the board for this long, in ms. */
const CALM = 1500

/**
 * Whether the flat board stands in for a 3D table that is not laid yet. It goes away when the table
 * is there, but never in the middle of something: a choice, a hand on the board, or a move that is
 * still being shown.
 */
export function useStandIn(isLaid: boolean, { view, targets, selection, pending }: BoardProps) {
  const mustAct = view.type === 'seat' && view.public.must_act.includes(view.seat)
  const [isLate, setLate] = useState(false)
  useEffect(() => {
    if (isLaid) return
    const timer = setTimeout(() => setLate(true), PATIENCE)
    return () => {
      clearTimeout(timer)
      setLate(false)
    }
  }, [isLaid])

  const [stands, setStands] = useState(false)
  if (!stands && isLate && !isLaid && mustAct) setStands(true)

  const hand = useRef({ isDown: false, last: 0 })
  const isChoosing = !!targets?.length || !!selection || !!pending
  useEffect(() => {
    if (!stands || !isLaid || isChoosing) return
    const start = performance.now()
    const timer = setInterval(() => {
      const { isDown, last } = hand.current
      if (!isDown && performance.now() - Math.max(start, last) >= CALM) setStands(false)
    }, 250)
    return () => clearInterval(timer)
    // Each new state is a move that is shown.
  }, [stands, isLaid, isChoosing, view])

  /** For the element around the flat board: it notices the player's hand. */
  const watch = useCallback((element: HTMLElement | null) => {
    if (!element) return
    const over = new AbortController()
    const { signal } = over
    const touch = (isDown: boolean) => () => {
      hand.current = { isDown, last: performance.now() }
    }
    const options = { signal, capture: true, passive: true }
    element.addEventListener('pointerdown', touch(true), options)
    // The finger may leave the board before it goes up.
    for (const name of ['pointerup', 'pointercancel']) {
      window.addEventListener(name, touch(false), options)
    }
    for (const name of ['wheel', 'keydown']) element.addEventListener(name, touch(false), options)
    return () => over.abort()
  }, [])
  return { stands, watch }
}
