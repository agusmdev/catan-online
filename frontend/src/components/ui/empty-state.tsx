import * as React from 'react'
import { cn } from '@/lib/utils'

interface EmptyStateProps {
  /** A drawing from GameIcon or an icon. */
  icon: React.ReactNode
  title: string
  /** What to do next, in one sentence. */
  description: string
  action?: React.ReactNode
  className?: string
}

/** Nothing here yet: says why, and gives the next step. */
function EmptyState({ icon, title, description, action, className }: EmptyStateProps) {
  return (
    <div className={cn('flex flex-col items-center px-4 py-8 text-center', className)}>
      <div className="mb-3 text-muted-foreground [&_svg]:size-14">{icon}</div>
      <p className="font-display text-xl text-balance">{title}</p>
      <p className="mt-1 max-w-[36ch] text-muted-foreground">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}

export { EmptyState }
