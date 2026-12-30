import { Gate } from '@/components/Gate'
import { PaintedIcon } from '@/components/PaintedPicture'
import { EmptyState } from '@/components/ui/empty-state'

interface DeadEndProps {
  title: string
  text: string
  /** The ways on. The best one comes last, next to the thumb. */
  children: React.ReactNode
}

/** A room that cannot be shown: says why, and always gives a way on. */
export function DeadEnd({ title, text, children }: DeadEndProps) {
  return (
    <Gate role="alert">
      <EmptyState
        icon={<PaintedIcon name="door-closed" className="size-12" />}
        title={title}
        description={text}
        action={<div className="flex flex-wrap justify-center gap-2">{children}</div>}
      />
    </Gate>
  )
}
