import type { ReactNode, Ref } from 'react'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import '../table3d/table3d.css'

export interface ConfirmBarProps {
  /** What to do now, or the question about the trial. Read out when it changes. */
  title: string
  /** Only for screen readers, after the title: the name of the chosen place. */
  spoken?: string
  /** Beside the title: what it costs, or what it gives. */
  aside?: ReactNode
  /** One quiet line. Hidden while there is something to confirm. */
  hint?: string
  /** The button that gives up. Leave it out when there is nothing to give up. */
  onCancel?: () => void
  cancelLabel?: string
  /** The one main action. Leave it out until the player has chosen. */
  onConfirm?: () => void
  confirmLabel?: string
  /** The name of that button for screen readers. It starts with its label. */
  confirmName?: string
  /** The confirmation is on its way. */
  loading?: boolean
  disabled?: boolean
  /** Large text, or a low window: the bar has the place of the actions, as low as it can be. */
  below?: boolean
  /** On a wide table: a sheet of its own over the actions, and the hand stays as it is. */
  beside?: boolean
  /** The bar itself, to measure it. */
  ref?: Ref<HTMLDivElement>
}

/**
 * The strip at the bottom edge of the board: near the thumb, near the eye, always in the same place
 * and of the same height. The board leaves room for it (`insets`), so it never covers the island.
 * Its parent is the positioned element around the board. With large text it would need most of the
 * board, so it goes `below`.
 */
export function ConfirmBar({
  title,
  spoken,
  aside,
  hint,
  onCancel,
  cancelLabel = t.placing.cancel,
  onConfirm,
  confirmLabel,
  confirmName,
  loading = false,
  disabled = false,
  below = false,
  beside = false,
  ref,
}: ConfirmBarProps) {
  const hasButtons = !!onConfirm || !!onCancel || loading
  const buttons = hasButtons && (
    <div className={cn('flex', below ? 'flex-wrap gap-[8px]' : 'gap-2')}>
      {(onCancel || loading) && (
        <Button
          variant="secondary"
          className={below || beside ? 'flex-auto px-2' : 'h-12 flex-1 @md:flex-none'}
          disabled={loading}
          onClick={onCancel}
        >
          {cancelLabel}
        </Button>
      )}
      {(onConfirm || loading) && (
        <Button
          className={below || beside ? 'flex-auto px-2' : 'h-12 flex-[1.35] @md:flex-none @md:px-6'}
          aria-label={confirmName}
          loading={loading}
          disabled={disabled}
          onClick={onConfirm}
        >
          {confirmLabel}
        </Button>
      )}
    </div>
  )
  const question = (
    <p role="status" className="leading-tight font-bold text-balance">
      {title}
      {spoken && <span className="sr-only"> {spoken}</span>}
    </p>
  )
  if (beside) {
    return (
      <div
        ref={ref}
        className="surface-vellum t3-sheet pointer-events-auto grid gap-2.5 px-4 py-3 transition-opacity duration-quick ease-out starting:opacity-0"
      >
        <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
          {question}
          {aside}
        </div>
        {hint && !onConfirm && <p className="text-sm text-muted-foreground">{hint}</p>}
        {buttons}
      </div>
    )
  }
  if (below) {
    return (
      <div
        ref={ref}
        // Only the words are large: spaces that grew with them would push the buttons off a low window.
        className="surface-table sticky bottom-0 z-hud shrink-0 px-[8px] pt-[8px] pb-[max(8px,env(safe-area-inset-bottom))]"
      >
        <div className="surface-vellum flex flex-col gap-[8px] rounded-lg border border-line-strong p-[8px]">
          <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
            {question}
            {aside}
          </div>
          {hint && !onConfirm && (
            <p className="t3-hint text-sm leading-snug text-muted-foreground">{hint}</p>
          )}
          {buttons}
        </div>
      </div>
    )
  }
  return (
    <div className="pointer-events-none @container absolute inset-x-2 bottom-4 short:bottom-2 z-hud flex justify-center">
      <div
        ref={ref}
        className="surface-vellum pointer-events-auto flex min-h-27 w-full max-w-xl flex-col justify-center gap-1.5 p-2 t3-sheet transition-[opacity,transform] duration-quick ease-out @md:min-h-19 short:min-h-14 short:py-1! @md:flex-row @md:items-center @md:gap-4 @md:p-3 @md:pl-4 motion-safe:starting:translate-y-2 starting:opacity-0"
      >
        <div className="flex min-h-9 items-center justify-between gap-2 px-1 @md:min-w-0 @md:flex-1 @md:flex-wrap @md:justify-start @md:gap-x-4 @md:gap-y-0 @md:px-0">
          {question}
          {aside}
          {hint && !onConfirm && (
            <p className="hidden basis-full text-sm text-muted-foreground @md:block">{hint}</p>
          )}
        </div>
        {hint && !onConfirm && (
          <p className="px-1 text-sm leading-snug text-muted-foreground @md:hidden">{hint}</p>
        )}
        {buttons}
      </div>
    </div>
  )
}
