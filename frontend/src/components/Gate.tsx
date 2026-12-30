import { Scene } from '@/components/Scene'
import { Card } from '@/components/ui/card'
import { cn } from '@/lib/utils'

/**
 * Before the closed door of the hall, a lantern on each side: for who is not in yet, and for what
 * did not open. One sheet of vellum with one thing to do.
 */
export function Gate({
  wide = false,
  children,
  ...props
}: React.ComponentProps<'div'> & {
  /** Room for two forms side by side, from `@2xl`: large text needs one under the other. */
  wide?: boolean
}) {
  return (
    <div className="surface-hall relative flex min-h-dvh items-start justify-center px-3 pt-28 pb-8 sm:items-center sm:px-4 short:pt-20 short:pb-4">
      <div aria-hidden className="absolute inset-0 overflow-clip">
        <Scene name="gate" first className="object-[50%_30%]" />
      </div>
      <Card
        className={cn(
          'relative @container w-full [--sheet-shadow:var(--shadow-float)]',
          wide ? 'max-w-md md:max-w-3xl' : 'max-w-md'
        )}
        {...props}
      >
        {children}
      </Card>
    </div>
  )
}
