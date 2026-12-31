import { DiscardPanel } from '../robber/DiscardPanel'
import { kindsOf } from '../hand/kinds'
import type { TaskProps } from './tasks'

/** Choosing what to give back after a seven (R-SEVEN-1). */
export function DiscardTask({ play: { legal, view, busy, send } }: TaskProps) {
  return (
    legal && <DiscardPanel legal={legal} kinds={kindsOf(view.public)} busy={busy} onMove={send} />
  )
}
