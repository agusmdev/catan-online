import { Suspense } from 'react'
import { Link } from '@tanstack/react-router'
import { ArrowLeftIcon } from 'lucide-react'
import { buttonVariants } from '@/components/ui/button'
import { WithExpansion } from '@/features/expansions/WithExpansion'
import { useGameStatistics, useReplay } from '@/hooks/useFinishedGame'
import { t } from '@/i18n/es'
import { LOADING_3D } from '@/lib/art3d'
import { EndProblem } from './EndProblem'
import { ReplayViewer } from './ReplayViewer'
import { usePlayback } from './usePlayback'

const text = t.end.replay

/** /partida/$gameId/repeticion: the whole window, as during the game. */
export function ReplayPage({ gameId, turn = 0 }: { gameId: string; turn?: number }) {
  // The replay has seats; the statistics know who sat there.
  const statistics = useGameStatistics(gameId)
  const replay = useReplay(gameId)
  const playback = usePlayback(replay.steps, replay.lastSeq, turn)
  const error = statistics.error ?? replay.error
  const loading = (
    <div
      role="status"
      className="grid h-full place-content-center justify-items-center gap-3 p-6 text-center"
    >
      <img src={LOADING_3D} alt="" className="art size-40" />
      <p className="font-display text-2xl">{text.loading}</p>
      <Link
        to="/partida/$gameId/resumen"
        params={{ gameId }}
        className={buttonVariants({ variant: 'ghost' })}
      >
        <ArrowLeftIcon aria-hidden />
        {text.back}
      </Link>
    </div>
  )

  return (
    <div className="surface-table oak fixed inset-0 z-nav overflow-hidden">
      <h1 className="sr-only">{text.title}</h1>
      {error ? (
        <div className="grid h-full content-center justify-items-center overflow-y-auto p-4">
          <div className="w-full max-w-lg">
            <EndProblem
              error={error}
              onRetry={() => {
                if (statistics.error) void statistics.refetch()
                if (replay.error) replay.retry()
              }}
            />
          </div>
        </div>
      ) : statistics.data && playback ? (
        <Suspense fallback={loading}>
          <WithExpansion type={replay.steps[0]?.view.public.expansion?.type}>
            <ReplayViewer
              game={statistics.data.game}
              steps={replay.steps}
              playback={playback}
              onRetry={replay.stalled ? replay.retry : null}
            />
          </WithExpansion>
        </Suspense>
      ) : (
        loading
      )}
    </div>
  )
}
