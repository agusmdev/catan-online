import { createFileRoute } from '@tanstack/react-router'
import { QueueScreen } from '@/features/queue/QueueScreen'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

export const Route = createFileRoute('/_authed/clasificatoria')({
  head: pageHead(t.matchmaking.title),
  component: QueueScreen,
})
