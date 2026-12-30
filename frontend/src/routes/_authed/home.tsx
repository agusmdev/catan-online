import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { LoadError } from '@/components/LoadError'
import { Page } from '@/components/Page'
import { PageLoading } from '@/components/PageLoading'
import { Card } from '@/components/ui/card'
import { HomePage } from '@/features/home/HomePage'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

export const Route = createFileRoute('/_authed/home')({
  /** ?nuevo=true: a guest that one click created, who has not chosen a name yet. */
  validateSearch: (search: Record<string, unknown>): { nuevo?: true } =>
    search['nuevo'] === true ? { nuevo: true } : {},
  head: pageHead(t.common.nav.home),
  component: Home,
})

function Home() {
  const { data: user, error, retry } = useCurrentUser()
  const { nuevo } = Route.useSearch()
  const navigate = useNavigate()
  if (user) {
    return (
      <HomePage
        user={user}
        isNew={nuevo}
        onWelcomed={() => void navigate({ to: '/home', replace: true })}
      />
    )
  }
  if (!error) return <PageLoading scene="door" />
  return (
    <Page scene="door" title={t.common.nav.home}>
      <Card className="p-4 sm:p-6">
        <LoadError title={t.account.loadFailed} error={error} onRetry={() => void retry()} />
      </Card>
    </Page>
  )
}
