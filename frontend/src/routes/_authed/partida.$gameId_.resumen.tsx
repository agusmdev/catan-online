import { createFileRoute } from '@tanstack/react-router'
import { SummaryPage } from '@/features/game/end/SummaryPage'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

export const Route = createFileRoute('/_authed/partida/$gameId_/resumen')({
  head: pageHead(t.end.summary.title),
  component: FinishedGamePage,
})

function FinishedGamePage() {
  const { gameId } = Route.useParams()
  return <SummaryPage key={gameId} gameId={gameId} />
}
