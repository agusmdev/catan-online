import { DiscardPanel } from '../robber/DiscardPanel'
import type { TaskProps } from './tasks'

/** Choosing what to give back after a seven (R-SEVEN-1). */
export function DiscardTask({ play: { legal, busy, send } }: TaskProps) {
  return legal && <DiscardPanel legal={legal} busy={busy} onMove={send} />
}
