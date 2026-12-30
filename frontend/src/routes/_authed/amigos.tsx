import { createFileRoute } from '@tanstack/react-router'
import { LoadError } from '@/components/LoadError'
import { Page } from '@/components/Page'
import { PageLoading } from '@/components/PageLoading'
import { Card } from '@/components/ui/card'
import { FriendsPage, GuestFriends } from '@/features/friends/FriendsPage'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

export const Route = createFileRoute('/_authed/amigos')({
  head: pageHead(t.friends.title),
  component: Friends,
})

function Friends() {
  const { data: user, error, retry } = useCurrentUser()
  if (!user && !error) return <PageLoading scene="board" />
  return (
    <Page scene="board" title={t.friends.title}>
      {!user ? (
        <Card className="p-4 sm:p-6">
          <LoadError title={t.account.loadFailed} error={error} onRetry={() => void retry()} />
        </Card>
      ) : user.is_guest ? (
        <GuestFriends />
      ) : (
        <FriendsPage />
      )}
    </Page>
  )
}
