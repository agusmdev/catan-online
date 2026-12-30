import * as React from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const badgeVariants = cva(
  'inline-flex min-h-6 max-w-full shrink-0 items-center gap-1 rounded-sm border px-2 text-xs font-bold [&_svg]:size-3.5',
  {
    variants: {
      variant: {
        neutral: 'border-line-strong bg-transparent text-foreground',
        /** Your turn, a new offer. */
        active: 'border-vermilion-deep bg-vermilion text-on-vermilion',
        /** Awards and victory points. */
        gold: 'border-quill bg-gold text-ink',
        success: 'border-success bg-transparent text-success',
        danger: 'border-link bg-transparent text-link',
      },
    },
    defaultVariants: { variant: 'neutral' },
  }
)

function Badge({
  className,
  variant,
  ...props
}: React.ComponentProps<'span'> & VariantProps<typeof badgeVariants>) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />
}

export { Badge }
