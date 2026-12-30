import { DiscardTask } from './DiscardTask'
import type { TaskName, TaskProps } from './tasks'
import { TradeTask } from './TradeTask'

/** The task in hand, without its title. */
export function TaskPanel({ task, ...props }: TaskProps & { task: TaskName }) {
  if (task === 'discard') return <DiscardTask {...props} />
  return <TradeTask {...props} />
}
