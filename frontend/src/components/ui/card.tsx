import * as React from 'react'
import { cn } from '@/lib/utils'

/**
 * A sheet of vellum on the table: the panel of every screen. `ornament` puts the
 * braid on its top edge; use it for one panel of a screen at most.
 */
function Card({
  className,
  ornament = false,
  children,
  ...props
}: React.ComponentProps<'div'> & { ornament?: boolean }) {
  return (
    <div
      data-slot="card"
      className={cn('surface-vellum sheet relative overflow-clip', className)}
      {...props}
    >
      {ornament && <div aria-hidden className="braid" />}
      {children}
    </div>
  )
}

function CardHeader({ className, ...props }: React.ComponentProps<'div'>) {
  return <div className={cn('flex flex-col gap-1 p-4 sm:p-5', className)} {...props} />
}

function CardTitle({ className, ...props }: React.ComponentProps<'div'>) {
  return <div className={cn('font-display text-xl text-balance', className)} {...props} />
}

function CardDescription({ className, ...props }: React.ComponentProps<'div'>) {
  return <div className={cn('text-base text-muted-foreground', className)} {...props} />
}

function CardContent({ className, ...props }: React.ComponentProps<'div'>) {
  return <div className={cn('p-4 pt-0 sm:p-5 sm:pt-0', className)} {...props} />
}

function CardFooter({ className, ...props }: React.ComponentProps<'div'>) {
  return (
    <div
      className={cn('flex flex-wrap items-center gap-2 p-4 pt-0 sm:p-5 sm:pt-0', className)}
      {...props}
    />
  )
}

export { Card, CardHeader, CardFooter, CardTitle, CardDescription, CardContent }
