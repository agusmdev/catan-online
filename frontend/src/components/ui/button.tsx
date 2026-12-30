import * as React from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { LoaderCircleIcon } from 'lucide-react'
import { cn } from '@/lib/utils'

const buttonVariants = cva(
  [
    'focus-ring relative inline-flex shrink-0 select-none items-center justify-center gap-2 rounded-md text-center font-bold',
    // Large text takes a second line instead of leaving the button or the screen.
    'max-w-full',
    'transition-[background-color,border-color,color,box-shadow,transform] duration-press ease-out motion-safe:active:scale-[0.97]',
    'disabled:pointer-events-none disabled:border-line disabled:bg-sunken disabled:text-faint',
    'aria-busy:cursor-progress [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*=size-])]:size-5',
  ],
  {
    variants: {
      variant: {
        /** Primary: sealing wax. One for each screen or dialog. */
        default:
          'carved border border-vermilion-deep bg-vermilion text-on-vermilion hover:bg-vermilion-deep disabled:border-vermilion-deep/60 disabled:bg-[color-mix(in_oklab,var(--color-vermilion)_30%,var(--background))] disabled:text-muted-foreground',
        /** Everything else a player can do here. */
        secondary:
          'carved border border-line-strong bg-raised text-foreground hover:border-foreground hover:bg-sunken',
        /** Same rank as secondary with no fill, for rows of equal choices. */
        outline: 'border border-line-strong bg-transparent text-foreground hover:bg-wash',
        /** Quiet: navigation, cancel, tools. */
        ghost: 'text-foreground hover:bg-wash disabled:bg-transparent',
        /** Dangerous: always with a verb that names the loss, never next to a primary. */
        destructive:
          'border-2 border-link bg-transparent text-link hover:bg-link hover:text-background',
        link: 'text-link underline decoration-1 underline-offset-4 hover:decoration-2 disabled:bg-transparent',
      },
      size: {
        default: 'min-h-touch px-4 py-1 text-base',
        /** Looks smaller; the touch area is still 44 px. Leave 8 px around it. */
        sm: 'min-h-9 px-3 py-1 text-sm after:absolute after:-inset-1',
        lg: 'min-h-13 px-6 py-1 text-lg',
        icon: 'size-touch',
      },
    },
    defaultVariants: {
      variant: 'default',
      size: 'default',
    },
  }
)

export type ButtonProps = React.ComponentProps<'button'> &
  VariantProps<typeof buttonVariants> & {
    /** Shows a spinner over the label and blocks the button. The width does not change. */
    loading?: boolean
  }

function Button({
  className,
  variant,
  size,
  loading = false,
  disabled,
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      className={cn(buttonVariants({ variant, size, className }))}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading ? (
        <>
          <span className="inline-flex items-center gap-2 opacity-0">{children}</span>
          <LoaderCircleIcon aria-hidden className="absolute animate-spin" />
        </>
      ) : (
        children
      )}
    </button>
  )
}

export { Button, buttonVariants }
