import { useCallback, useSyncExternalStore } from 'react'
import type { Seat } from '@/lib/engine/contract'
import type { Clocks } from '@/lib/socket/messages'

/** The clocks of a message, and `performance.now()` when it arrived (WS-CLOCK-1). */
export interface ArrivedClocks {
  clocks: Clocks
  arrivedAt: number
}

/** From here on a clock warns. A short clock warns in its last quarter. */
const WARNING_SECONDS = 15

export interface Countdown {
  /** Whole seconds left, never below 0. */
  seconds: number
  paused: boolean
  isEnding: boolean
}

const TICK_MS = 200

function subscribe(notify: () => void) {
  const timer = setInterval(notify, TICK_MS)
  return () => clearInterval(timer)
}
const never = () => () => {}

const toSeconds = (ms: number) => Math.max(0, Math.ceil(ms / 1000))

/**
 * Seconds until a moment on the server's clock, counted on this device from the
 * arrival of the message. Renders again only when the second changes.
 */
export function useSecondsUntil(time: number | null, { clocks, arrivedAt }: ArrivedClocks) {
  const total = time === null ? 0 : time - clocks.server_time
  const read = useCallback(
    () => toSeconds(total - (performance.now() - arrivedAt)),
    [total, arrivedAt]
  )
  return useSyncExternalStore(time === null ? never : subscribe, read, () => toSeconds(total))
}

/** The clock of a seat that must act, or null: no timer, or nothing to do. */
export function useSeatCountdown(arrived: ArrivedClocks, seat: Seat): Countdown | null {
  const clock = arrived.clocks.seats.find(other => other.seat === seat)
  const running = useSecondsUntil(clock?.type === 'running' ? clock.deadline : null, arrived)
  if (!clock) return null
  const paused = clock.type === 'paused'
  const seconds = paused ? toSeconds(clock.remaining_ms) : running
  const warning = Math.min(WARNING_SECONDS, clock.total_ms / 4000)
  return { seconds, paused, isEnding: !paused && seconds <= warning }
}

/** "1:05" */
export const clockText = (seconds: number) =>
  `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
