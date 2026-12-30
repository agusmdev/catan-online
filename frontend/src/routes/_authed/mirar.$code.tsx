import { createFileRoute } from '@tanstack/react-router'
import { WatchPage } from '@/features/room/WatchPage'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

/** Watch the game of an invitation without a seat, if its host allows it. */
export const Route = createFileRoute('/_authed/mirar/$code')({
  head: pageHead(t.spectator.wait.tab),
  component: Watch,
})

function Watch() {
  const { code } = Route.useParams()
  return <WatchPage key={code} code={code} />
}
