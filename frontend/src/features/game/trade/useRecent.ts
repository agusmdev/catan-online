import { useEffect, useState } from 'react'

/**
 * Something that just happened, for a few seconds. What was there when the screen opened is old
 * news and never shows.
 */
export function useRecent<Item extends { seq: number }>(item: Item | null, ms = 7000): Item | null {
  const [seen, setSeen] = useState(item?.seq ?? -1)
  const seq = item?.seq ?? -1
  useEffect(() => {
    if (seq <= seen) return
    const timer = setTimeout(() => setSeen(seq), ms)
    return () => clearTimeout(timer)
  }, [seq, seen, ms])
  return seq > seen ? item : null
}
