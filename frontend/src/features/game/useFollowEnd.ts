import { useCallback, useLayoutEffect, useRef, useState } from 'react'

/** Close enough to the end to count as reading the newest. */
const NEAR_END = 32

/**
 * For a list that grows at its end: it follows the newest line, unless the reader scrolled up.
 * `last` changes with each new line.
 */
export function useFollowEnd(last: unknown) {
  const element = useRef<HTMLDivElement | null>(null)
  const isFollowing = useRef(true)
  const [isBehind, setIsBehind] = useState(false)

  const goToEnd = useCallback(() => {
    if (element.current) element.current.scrollTop = element.current.scrollHeight
  }, [])
  useLayoutEffect(() => {
    if (isFollowing.current) goToEnd()
  }, [last, goToEnd])

  // The keyboard of a phone takes half of the list.
  const list = useCallback(
    (box: HTMLDivElement | null) => {
      element.current = box
      if (!box) return
      const observer = new ResizeObserver(() => {
        if (isFollowing.current) goToEnd()
      })
      observer.observe(box)
      return () => {
        observer.disconnect()
        element.current = null
      }
    },
    [goToEnd]
  )
  const onScroll = () => {
    const box = element.current
    if (!box) return
    isFollowing.current = box.scrollHeight - box.scrollTop - box.clientHeight < NEAR_END
    setIsBehind(!isFollowing.current)
  }
  return { list, onScroll, isBehind, goToEnd }
}
