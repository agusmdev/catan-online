import { createFileRoute } from '@tanstack/react-router'
import { JoinPage } from '@/features/room/JoinPage'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

/** The invitation link. /login lets a friend without an account in as a guest, and leads back here. */
export const Route = createFileRoute('/_authed/unirse/$code')({
  head: pageHead(t.room.join.title),
  component: Join,
})

function Join() {
  const { code } = Route.useParams()
  return <JoinPage key={code} code={code} />
}
