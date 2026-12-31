import { useSyncExternalStore } from 'react'

/**
 * How the game screen is laid out. In all three the board keeps a useful size. "1280 px" is 80rem:
 * with larger text the side columns need more, so the window must be wider before it gets them.
 *
 * - `column`, portrait: one column. The board takes what the rest leaves, but never less than 66vw
 *   or 45dvh. When large text needs more room, the page scrolls and the action bar stays at the
 *   bottom.
 * - `side`, landscape below 1280 px wide or up to 640 px high (phones on their side, small
 *   laptops): the board has the full height on the left. Rivals, hand and actions share one column
 *   on its right, 19 to 22rem wide and at most half of the window, which scrolls by itself.
 * - `wide`, everything else: players and log on the left, hand and shop on the right.
 *
 * In `column` and `side` the shop, the development cards, the tasks, the log and the details of the
 * players open in sheets.
 */
export type GameLayout = 'column' | 'side' | 'wide'

const LANDSCAPE = '(orientation:landscape)'
const LOW = '(max-height:640px)'
const WIDE_REM = 80

function subscribe(listener: () => void) {
  window.addEventListener('resize', listener)
  // The size of the text can change too, and no event tells it.
  const ruler = document.createElement('div')
  ruler.style.cssText = 'position:absolute;visibility:hidden;width:1rem;height:0'
  document.body.append(ruler)
  const observer = new ResizeObserver(listener)
  observer.observe(ruler)
  return () => {
    window.removeEventListener('resize', listener)
    observer.disconnect()
    ruler.remove()
  }
}

function read(): GameLayout {
  // A media query in rem would not see the size that the page itself sets.
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize)
  const isWide = window.innerWidth >= WIDE_REM * rem
  const isLandscape = window.matchMedia(LANDSCAPE).matches
  if (isLandscape && (!isWide || window.matchMedia(LOW).matches)) return 'side'
  return isWide ? 'wide' : 'column'
}

export const useGameLayout = (): GameLayout => useSyncExternalStore(subscribe, read, () => 'column')

/** A wide window too low for a sheet with the state of a scenario between the plates and the bank. */
const IS_LOW = '(max-height:819px)'

export const useIsLow = () =>
  useSyncExternalStore(
    listener => {
      const query = window.matchMedia(IS_LOW)
      query.addEventListener('change', listener)
      return () => query.removeEventListener('change', listener)
    },
    () => window.matchMedia(IS_LOW).matches,
    () => false
  )
