import * as React from 'react'
import { controlClass } from '@/components/ui/control'
import { cn } from '@/lib/utils'

export type InputProps = React.ComponentProps<'input'>

function Input({ className, ...props }: InputProps) {
  return (
    <input
      className={cn(
        controlClass,
        'min-h-touch file:border-0 file:bg-transparent file:font-bold',
        className
      )}
      {...props}
    />
  )
}

export { Input }
