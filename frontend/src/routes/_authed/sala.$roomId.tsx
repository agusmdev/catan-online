import { createFileRoute } from '@tanstack/react-router'
import { RoomScreen } from '@/features/room/RoomScreen'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

export const Route = createFileRoute('/_authed/sala/$roomId')({
  head: pageHead(t.room.tab),
  component: RoomPage,
})

function RoomPage() {
  const { roomId } = Route.useParams()
  return <RoomScreen key={roomId} roomId={roomId} />
}
