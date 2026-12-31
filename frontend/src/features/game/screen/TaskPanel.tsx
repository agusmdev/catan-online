import { Suspense } from 'react'
import { partsOf } from '@/features/expansions/registry'
import { DiscardTask } from './DiscardTask'
import type { TaskName, TaskProps } from './tasks'
import { TradeTask } from './TradeTask'

/** The task in hand, without its title. */
export function TaskPanel({ task, ...props }: TaskProps & { task: TaskName }) {
  if (task === 'discard') return <DiscardTask {...props} />
  const { phase } = props.play.view.public
  if (task === 'expansion') {
    const { Task } = phase.type === 'expansion' ? partsOf(phase.phase) : {}
    return (
      <Suspense fallback={<div className="min-h-56" />}>
        {Task && <Task.Panel play={props.play} />}
      </Suspense>
    )
  }
  return <TradeTask {...props} />
}
