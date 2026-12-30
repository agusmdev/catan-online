import { useSyncExternalStore } from 'react'

function subscribe(listener: () => void) {
  const view = window.visualViewport
  view?.addEventListener('resize', listener)
  view?.addEventListener('scroll', listener)
  return () => {
    view?.removeEventListener('resize', listener)
    view?.removeEventListener('scroll', listener)
  }
}

/** As text, because the store compares by identity. */
function read(): string {
  const view = window.visualViewport
  // Who zooms in sees a part of the window too, but nothing covers the rest.
  if (!view || view.scale > 1.01) return ''
  const below = Math.round(window.innerHeight - view.height - view.offsetTop)
  return below > 0 ? `${below} ${Math.round(view.height)}` : ''
}

/**
 * Where a sheet at the lower edge must stand while the keyboard of a phone covers a part of the
 * window. The browser says it only here: `dvh` and `bottom: 0` do not know about the keyboard.
 */
export function useVisibleWindow(): React.CSSProperties | undefined {
  const seen = useSyncExternalStore(subscribe, read, () => '')
  if (!seen) return undefined
  const [bottom, height] = seen.split(' ')
  return { bottom: `${bottom}px`, maxHeight: `${height}px` }
}
