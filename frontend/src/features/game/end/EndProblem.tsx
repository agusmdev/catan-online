import { Link } from '@tanstack/react-router'
import { LoadError } from '@/components/LoadError'
import { buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { t } from '@/i18n/es'
import { ApiError } from '@/lib/api-client'
import { LOADING_3D } from '@/lib/art3d'

const text = t.end.problem

/** There is nothing to show: a kind reason when that is final, or else a way to try again. */
export function EndProblem({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const code = error instanceof ApiError ? error.code : undefined
  if (code !== 'replay_not_available' && code !== 'game_not_finished' && code !== 'not_found') {
    return (
      <Card className="p-4 sm:p-6">
        <LoadError title={text.failed} error={error} onRetry={onRetry} />
      </Card>
    )
  }
  return (
    <Card>
      <EmptyState
        icon={<img src={LOADING_3D} alt="" className="art size-32" />}
        title={text[code].title}
        description={text[code].description}
        action={
          <Link to="/home" className={buttonVariants()}>
            {t.errors.notFound.backHome}
          </Link>
        }
      />
    </Card>
  )
}
