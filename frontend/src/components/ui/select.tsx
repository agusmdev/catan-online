import * as React from 'react'
import { ChevronDownIcon } from 'lucide-react'
import { controlClass } from '@/components/ui/control'
import { cn } from '@/lib/utils'

/** The browser's own select: phones open their native picker, and the keyboard just works. */
function Select({ className, children, ...props }: React.ComponentProps<'select'>) {
  return (
    <span className="relative block w-full">
      <select
        className={cn(controlClass, 'peer min-h-touch appearance-none pr-[40px]', className)}
        {...props}
      >
        {children}
      </select>
      <ChevronDownIcon
        aria-hidden
        className="pointer-events-none absolute top-1/2 right-[12px] size-[20px] -translate-y-1/2 text-muted-foreground peer-disabled:text-faint"
      />
    </span>
  )
}

export { Select }
