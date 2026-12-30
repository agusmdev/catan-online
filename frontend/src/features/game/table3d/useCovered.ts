import { useLayoutEffect, useRef, useState, useSyncExternalStore } from 'react'
import type { Insets } from '@/features/board/camera'
import type { GameLayout } from '../screen/useLayout'

type Edge = 'top' | 'right' | 'bottom' | 'left'

/** How much of a thing at the side the island may go behind: its corners are only sea. */
const SHARE: Record<GameLayout, Record<Edge, number>> = {
  column: { top: 1, right: 0, bottom: 1, left: 0 },
  side: { top: 0, right: 1, bottom: 1, left: 1 },
  // What opens over the actions, such as the costs, never lies on a harbour.
  wide: { top: 0.7, right: 1, bottom: 1, left: 0 },
}

/** The oak of a plate hangs so much lower than its box: see .t3-oak::before in table3d.css. */
const LIP = 14
/** And so much wider at each side. */
const EAVES = 6
/** The tab with what goes on, under a plate of a phone. It comes and goes, and the island stays. */
const TAB = 28
/** The cards of the hand are turned, and more look out behind them: so much higher than its box. */
const FAN = 14
/** What always lies on the table, but not along a whole side. The boards add their own buttons. */
const THINGS = '[data-place], [data-lies]'

/**
 * The room at each side of the window that things on the table cover, for the camera. Mark them with
 * `data-covers="top"` and so on. It changes with the window and the size of the text, and never
 * because something happens in the game.
 */
export function useCovered(layout: GameLayout) {
  const root = useRef<HTMLDivElement>(null)
  const [insets, setInsets] = useState<Insets>({})

  useLayoutEffect(() => {
    const element = root.current
    if (!element) return
    const measure = () => {
      const all = element.getBoundingClientRect()
      const next: Record<Edge, number> = { top: 0, right: 0, bottom: 0, left: 0 }
      for (const thing of element.querySelectorAll<HTMLElement>('[data-covers]')) {
        const edge = thing.dataset.covers as Edge
        const box = thing.getBoundingClientRect()
        const covered = {
          top: box.bottom - all.top,
          right: all.right - box.left,
          bottom: all.bottom - box.top + (thing.matches('.t3-hand-place') ? FAN : 0),
          left: box.right - all.left,
        }[edge]
        next[edge] = Math.max(next[edge], Math.round(covered * SHARE[layout][edge]))
      }
      const free = element.querySelector<HTMLElement>('[data-free]')
      const bar = element.querySelector<HTMLElement>('[data-bar]')
      if (layout === 'column' && free && bar) {
        // Large text makes the page longer than the window. The island then has the part where the
        // free place stands when it is scrolled down to the bar, which stays at the bottom.
        const lowest = all.height - bar.offsetHeight - free.offsetHeight
        next.top = Math.max(0, Math.min(free.offsetTop, lowest))
        next.bottom = Math.max(bar.offsetHeight, all.height - next.top - free.offsetHeight)
        // On a phone with large text the plates stand over the whole width of the island.
        if (free.closest('[data-large]')) next.top += LIP
      }
      // With large text the things scroll over the scene, and the player comes closer to a place.
      const things = element.querySelector('[data-large]')
        ? []
        : [...element.querySelectorAll<HTMLElement>(THINGS)].map(thing => {
            const { left, top, right, bottom } = thing.getBoundingClientRect()
            return {
              left: Math.round(left - all.left) - EAVES,
              top: Math.round(top - all.top) - EAVES,
              right: Math.round(right - all.left) + EAVES,
              bottom: Math.round(bottom - all.top) + (thing.dataset.tab ? TAB : LIP),
            }
          })
      const now = { ...next, things }
      // The boards compare `things` by identity, so it stays the same one until something moved.
      setInsets(before => (JSON.stringify(before) === JSON.stringify(now) ? before : now))
    }
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    for (const thing of element.querySelectorAll(`[data-covers], [data-free], ${THINGS}`))
      observer.observe(thing)
    return () => observer.disconnect()
  }, [layout])

  return { root, insets }
}

/** Whether the development cards fit in the hand, beside the resources. */
const ROOM = '(orientation:portrait) and (min-width:700px), (min-width:1000px)'

export const useHasRoom = () =>
  useSyncExternalStore(
    listener => {
      const query = window.matchMedia(ROOM)
      query.addEventListener('change', listener)
      return () => query.removeEventListener('change', listener)
    },
    () => window.matchMedia(ROOM).matches,
    () => false
  )
