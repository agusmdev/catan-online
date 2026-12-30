import { hasOpenTrades, OpenTrades } from '../trade/OpenTrades'
import { TradePanel } from '../trade/TradePanel'
import type { TaskProps } from './tasks'

/** What is open between players, or making something new: each one opens the other. */
export function TradeTask({ play, onDone, onNew, start = 'open' }: TaskProps) {
  const { view, names, legal, busy, send } = play
  const props = { view, names, legal, busy, onMove: send }
  return start === 'open' && hasOpenTrades(view) ? (
    <OpenTrades {...props} onEdit={onNew} />
  ) : (
    <TradePanel {...props} onSent={onDone} />
  )
}
