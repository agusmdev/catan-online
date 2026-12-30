import * as React from 'react'
import { buttonVariants, type ButtonProps } from '@/components/ui/button'
import { cn } from '@/lib/utils'

interface PopoverProps extends Pick<ButtonProps, 'variant' | 'size'> {
  /** What the button shows. An icon alone also needs `triggerLabel`. */
  trigger: React.ReactNode
  triggerLabel?: string
  className?: string
  children: React.ReactNode
}

/**
 * Extra detail on tap: the browser's own popover, so Escape, a tap outside and
 * the focus need no code. It opens under its button, or above when there is no
 * room. An older browser shows it in the middle of the screen.
 */
function Popover({
  trigger,
  triggerLabel,
  variant = 'ghost',
  size,
  className,
  children,
}: PopoverProps) {
  const id = React.useId()
  const anchorName = `--${id.replace(/[^a-zA-Z0-9]/g, '')}`
  return (
    <>
      <button
        type="button"
        popoverTarget={id}
        aria-label={triggerLabel}
        style={{ anchorName } as React.CSSProperties}
        className={buttonVariants({ variant, size })}
      >
        {trigger}
      </button>
      <div
        id={id}
        popover="auto"
        style={{ positionAnchor: anchorName } as React.CSSProperties}
        className={cn(
          'floating surface-vellum w-72 max-w-[calc(100vw-1.5rem)] rounded-lg border border-line-strong p-4 shadow-float open:animate-pop-in',
          className
        )}
      >
        {children}
      </div>
    </>
  )
}

export { Popover }
