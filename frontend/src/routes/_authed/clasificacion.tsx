import { createFileRoute, Link } from '@tanstack/react-router'
import { LoadError } from '@/components/LoadError'
import { PageLoading } from '@/components/PageLoading'
import { buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { GuestInvitation } from '@/features/ranking/GuestInvitation'
import { Leaderboard } from '@/features/ranking/Leaderboard'
import { RankingPage } from '@/features/ranking/RankingPage'
import { StandingCard } from '@/features/ranking/StandingCard'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

export const Route = createFileRoute('/_authed/clasificacion')({
  head: pageHead(t.ranking.title),
  component: LeaderboardPage,
})

function LeaderboardPage() {
  const { data: user, error, retry } = useCurrentUser()
  if (!user && !error) return <PageLoading scene="ledger" />
  if (!user) {
    return (
      <RankingPage title={t.ranking.title}>
        <Card className="p-4 sm:p-6">
          <LoadError title={t.account.loadFailed} error={error} onRetry={() => void retry()} />
        </Card>
      </RankingPage>
    )
  }
  const history = (
    <Link
      to="/jugador/$userId"
      params={{ userId: user.id }}
      className={buttonVariants({ variant: 'secondary', className: 'w-full' })}
    >
      {t.ranking.standing.history}
    </Link>
  )
  return (
    <RankingPage
      title={t.ranking.title}
      lead={t.ranking.lead}
      aside={
        user.is_guest ? (
          <Card className="space-y-3 p-4 sm:p-6">
            <GuestInvitation redirect="/clasificacion" />
            {history}
          </Card>
        ) : (
          <StandingCard userId={user.id} isYou>
            <div className="space-y-3">
              <Link to="/clasificatoria" className={buttonVariants({ className: 'w-full' })}>
                {t.matchmaking.search}
              </Link>
              {history}
            </div>
          </StandingCard>
        )
      }
    >
      <Leaderboard userId={user.id} />
    </RankingPage>
  )
}
