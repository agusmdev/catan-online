import { createFileRoute } from '@tanstack/react-router'
import { ReplayPage } from '@/features/game/end/ReplayPage'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

export const Route = createFileRoute('/_authed/partida/$gameId_/repeticion')({
  /** ?turno=12: begin at that turn. */
  validateSearch: (search: Record<string, unknown>): { turno?: number } => {
    const turn = Number(search['turno'])
    return Number.isInteger(turn) && turn > 0 ? { turno: turn } : {}
  },
  head: pageHead(t.end.replay.title),
  component: ReplayRoute,
})

function ReplayRoute() {
  const { gameId } = Route.useParams()
  const { turno } = Route.useSearch()
  return <ReplayPage key={gameId} gameId={gameId} turn={turno} />
}
