import { useCallback, useSyncExternalStore } from 'react'

function everySecond(notify: () => void) {
  const timer = setInterval(notify, 200)
  return () => clearInterval(timer)
}

/** Whole seconds in the queue, counted on this device from what the server said. */
export function useSecondsSince({ ms, at }: { ms: number; at: number }) {
  const read = useCallback(
    () => Math.max(0, Math.floor((ms + performance.now() - at) / 1000)),
    [ms, at]
  )
  return useSyncExternalStore(everySecond, read)
}

/** Whole seconds until a moment of `Date.now()`, which goes on while the device sleeps. */
export function useSecondsLeft(until: number | null) {
  const read = useCallback(
    () => (until === null ? 0 : Math.max(0, Math.ceil((until - Date.now()) / 1000))),
    [until]
  )
  return useSyncExternalStore(everySecond, read)
}

/** 65 -> "1:05", 7265 -> "2:01:05" */
export function clock(seconds: number) {
  const two = (value: number) => String(value).padStart(2, '0')
  const minutes = Math.floor(seconds / 60)
  const rest = two(seconds % 60)
  return minutes < 60
    ? `${minutes}:${rest}`
    : `${Math.floor(minutes / 60)}:${two(minutes % 60)}:${rest}`
}
