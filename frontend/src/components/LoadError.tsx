import { Icon } from '@/components/Icon'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { getErrorMessage } from '@/lib/error-handler'

/** Something did not load: what, why, and a way to try again. */
export function LoadError({
  title,
  error,
  onRetry,
}: {
  title: string
  error: unknown
  onRetry: () => void
}) {
  return (
    <div role="alert" className="flex flex-col items-start gap-2">
      <p className="flex items-center gap-2 font-bold">
        <Icon name="warning" className="text-link" />
        {title}
      </p>
      <p className="text-muted-foreground">{getErrorMessage(error)}</p>
      <Button variant="secondary" className="mt-1" onClick={onRetry}>
        {t.common.retry}
      </Button>
    </div>
  )
}
