import * as React from 'react'
import { cn } from '@/lib/utils'

/** The shape of what is loading. Put it in a parent with aria-busy and a text for screen readers. */
function Skeleton({ className, ...props }: React.ComponentProps<'div'>) {
  return (
    <div
      aria-hidden
      className={cn('max-w-full animate-breathe rounded-md bg-sunken', className)}
      {...props}
    />
  )
}

export { Skeleton }
