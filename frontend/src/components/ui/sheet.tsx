import * as React from 'react'
import * as DialogPrimitive from '@radix-ui/react-dialog'
import { XIcon } from 'lucide-react'
import { buttonVariants } from '@/components/ui/button'
import { DialogOverlay, useFocusReturn } from '@/components/ui/dialog'
import { t } from '@/i18n/es'
import { isMeantFor, onceDrawn } from '@/lib/settle'
import { cn } from '@/lib/utils'

const Sheet = DialogPrimitive.Root
const SheetTrigger = DialogPrimitive.Trigger
const SheetClose = DialogPrimitive.Close

/**
 * A panel from the bottom edge, near the thumb. From 768 px it is a centred
 * dialog. Put the main action in `footer`: it stays in view while the rest scrolls.
 */
function SheetContent({
  title,
  description,
  note,
  overlayClassName,
  footer,
  className,
  children,
  onPointerDownOutside,
  ...props
}: Omit<React.ComponentProps<typeof DialogPrimitive.Content>, 'title'> & {
  title: string
  description?: string
  /** One line that stays in view over the content. */
  note?: React.ReactNode
  /** Where what lies behind stays in view, such as the island during a trade. */
  overlayClassName?: string
  footer?: React.ReactNode
}) {
  /** When it was in sight. Never, until it was drawn. */
  const openedAt = React.useRef(Infinity)
  // The same function each time, so that it runs when the sheet opens and not on each render.
  const markOpened = React.useCallback((sheet: HTMLElement | null) => {
    openedAt.current = Infinity
    if (!sheet) return
    return onceDrawn(drawnAt => {
      openedAt.current = drawnAt
    })
  }, [])
  const focusReturn = useFocusReturn()
  return (
    <DialogPrimitive.Portal>
      <DialogOverlay className={overlayClassName} />
      <DialogPrimitive.Content
        {...(description ? {} : { 'aria-describedby': undefined })}
        className={cn(
          'surface-vellum fixed inset-x-0 bottom-0 z-dialog flex max-h-[85dvh] flex-col overflow-clip sheet [--sheet-shadow:var(--shadow-float)] outline-none',
          'data-[state=open]:animate-sheet-in data-[state=closed]:animate-sheet-out',
          'md:inset-0 md:m-auto md:h-fit md:max-w-lg md:data-[state=open]:animate-pop-in md:data-[state=closed]:animate-pop-out',
          className
        )}
        {...focusReturn}
        {...props}
        ref={markOpened}
        onPointerDownOutside={event => {
          if (!isMeantFor(event.detail.originalEvent, openedAt.current)) event.preventDefault()
          onPointerDownOutside?.(event)
        }}
      >
        <div aria-hidden className="braid shrink-0 border-t-0" />
        <header className="flex items-start gap-2 py-2 pr-2 pl-4 sm:pl-6">
          <div className="min-w-0 flex-1 pt-2">
            <DialogPrimitive.Title className="text-xl">{title}</DialogPrimitive.Title>
            {description && (
              <DialogPrimitive.Description className="text-muted-foreground">
                {description}
              </DialogPrimitive.Description>
            )}
          </div>
          <DialogPrimitive.Close className={buttonVariants({ variant: 'ghost', size: 'icon' })}>
            <XIcon aria-hidden />
            <span className="sr-only">{t.common.close}</span>
          </DialogPrimitive.Close>
        </header>
        {note}
        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 pb-4 sm:px-6">
          {children}
        </div>
        {footer && (
          <footer className="flex flex-wrap gap-2 border-t border-line p-4 pb-[max(1rem,env(safe-area-inset-bottom))] *:flex-1 sm:px-6">
            {footer}
          </footer>
        )}
      </DialogPrimitive.Content>
    </DialogPrimitive.Portal>
  )
}

export { Sheet, SheetClose, SheetContent, SheetTrigger }
