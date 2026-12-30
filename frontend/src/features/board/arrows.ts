/**
 * The keyboard on the board, for any way of drawing it. A board draws one button for each offered
 * place, in `inReadingOrder`, with:
 *
 * - `data-target={placeKey(target)}` and its name from `placeName`;
 * - `tabIndex` 0 for the one of `useTabStop` and -1 for the others;
 * - `focusByArrow` on the keys that reach them.
 *
 * placing/usePlacing and keyboard/FocusKeeper find the places by those attributes.
 */
import { useState, type FocusEvent } from 'react'
import { sameTarget, type BoardTarget } from './aim'
import { placeKey, type Layout } from './geometry'

/** From the top of the board down, and from left to right. */
export function inReadingOrder(
  { placePoint }: Layout,
  targets: readonly BoardTarget[]
): BoardTarget[] {
  return targets
    .map(target => ({ target, point: placePoint(target) }))
    .sort((a, b) => a.point.y - b.point.y || a.point.x - b.point.x)
    .map(({ target }) => target)
}

/** Going up or down, a place to the side counts as farther than it is. */
const ASIDE = 1.5

/**
 * The key of the place where this arrow leads, or null when the key is not one of ours.
 *
 * Left and right go through all of them in reading order and start again at the end, so that every
 * place can be reached however few are offered. Up and down take the nearest one above or below.
 */
export function arrowTo(
  island: Layout,
  targets: readonly BoardTarget[],
  from: string,
  key: string
): string | null {
  const { placePoint } = island
  const places = inReadingOrder(island, targets)
  const index = places.findIndex(target => placeKey(target) === from)
  if (index < 0) return null
  const at = (position: number) => placeKey(places[(position + places.length) % places.length])
  switch (key) {
    case 'ArrowLeft':
      return at(index - 1)
    case 'ArrowRight':
      return at(index + 1)
    case 'Home':
      return at(0)
    case 'End':
      return at(-1)
    case 'ArrowUp':
    case 'ArrowDown': {
      const here = placePoint(places[index])
      const way = key === 'ArrowUp' ? -1 : 1
      let best = { key: from, distance: Infinity }
      for (const target of places) {
        const { x, y } = placePoint(target)
        if ((y - here.y) * way <= 0.01) continue
        const distance = Math.hypot((x - here.x) * ASIDE, y - here.y)
        if (distance < best.distance) best = { key: placeKey(target), distance }
      }
      return best.key
    }
    default:
      return null
  }
}

/** Moves the focus when an arrow is pressed on a place inside `root`. True when it did. */
export function focusByArrow(
  event: KeyboardEvent,
  island: Layout,
  targets: readonly BoardTarget[],
  root: ParentNode
): boolean {
  if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return false
  const from = (event.target as HTMLElement).dataset.target
  const next = from && arrowTo(island, targets, from, event.key)
  if (!next) return false
  event.preventDefault()
  root.querySelector<HTMLElement>(`[data-target="${next}"]`)?.focus({ preventScroll: true })
  return true
}

/**
 * The one place of a group that the Tab key reaches. While the focus is in the group it is the place
 * that has it: were it the chosen one, Tab would go there and not out of the group. Coming back leads
 * to the chosen one. Spread `handlers` on the element around the places.
 */
export function useTabStop(selection: BoardTarget | null) {
  const [visited, setVisited] = useState('')
  return {
    stopOf: (offered: readonly BoardTarget[]) =>
      offered.find(target => placeKey(target) === visited) ??
      offered.find(target => sameTarget(target, selection)) ??
      offered[0],
    handlers: {
      onFocus: (event: FocusEvent<HTMLElement>) => setVisited(event.target.dataset.target ?? ''),
      onBlur: (event: FocusEvent<HTMLElement>) => {
        const isLeaving = !event.currentTarget.contains(event.relatedTarget)
        if (isLeaving && selection) setVisited('')
      },
    },
  }
}
