import { useEffect, useState, useSyncExternalStore } from 'react'

const WIDE = '(min-width:64rem)' // `lg`

function onResize(listener: () => void) {
  window.addEventListener('resize', listener)
  return () => window.removeEventListener('resize', listener)
}

/** Whether there is room for two columns: for a screen whose order depends on it. */
export const useIsWide = () =>
  useSyncExternalStore(
    onResize,
    () => window.matchMedia(WIDE).matches,
    () => false
  )

/** Whether the player reads with large text: from 120 % of the usual 16 px. */
export const useIsLargeText = () =>
  useSyncExternalStore(
    onTextSize,
    () => parseFloat(getComputedStyle(document.documentElement).fontSize) >= 16 * 1.2,
    () => false
  )

/** No event tells of another text size, but something one rem wide changes with it. */
function onTextSize(listener: () => void) {
  const probe = document.createElement('div')
  probe.style.cssText = 'position:fixed;width:1rem;visibility:hidden;pointer-events:none'
  document.body.append(probe)
  const observer = new ResizeObserver(listener)
  observer.observe(probe)
  return () => {
    observer.disconnect()
    probe.remove()
  }
}

/** Whether an element takes more than this part of the window's height. */
export function useIsTall(element: React.RefObject<HTMLElement | null>, part: number): boolean {
  const [isTall, setIsTall] = useState(false)
  // No list of dependencies: the element may be another one after any render.
  useEffect(() => {
    const target = element.current
    if (!target) return
    const measure = () => setIsTall(target.offsetHeight > window.innerHeight * part)
    const observer = new ResizeObserver(measure)
    observer.observe(target)
    const stop = onResize(measure)
    return () => {
      observer.disconnect()
      stop()
    }
  })
  return isTall
}
