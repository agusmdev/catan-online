import { createFileRoute, Link } from '@tanstack/react-router'
import { Icon } from '@/components/Icon'
import { buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { GuestInvitation } from '@/features/ranking/GuestInvitation'
import { PersonActions } from '@/features/moderation/PersonActions'
import { MatchHistory } from '@/features/ranking/MatchHistory'
import { RankingPage } from '@/features/ranking/RankingPage'
import { StandingCard } from '@/features/ranking/StandingCard'
import { useCurrentUser, usePerson } from '@/hooks/useCurrentUser'
import { useMatches } from '@/hooks/useRanking'
import { t } from '@/i18n/es'
import { ApiError } from '@/lib/api-client'
import { pageHead } from '@/lib/page-head'

export const Route = createFileRoute('/_authed/jugador/$userId')({
  head: pageHead(t.ranking.matches.title),
  component: PlayerPage,
})

const text = t.ranking.matches

function PlayerPage() {
  const { userId } = Route.useParams()
  const { data: user } = useCurrentUser()
  const query = useMatches(userId)
  const { data: person } = usePerson(userId)
  const isYou = user?.id === userId

  const leaderboard = (
    <Link
      to="/clasificacion"
      className={buttonVariants({ variant: 'secondary', className: 'w-full' })}
    >
      {t.ranking.standing.leaderboard}
    </Link>
  )
  // 422: the address holds no id at all.
  if (query.error instanceof ApiError && [404, 422].includes(query.error.status)) {
    return (
      <RankingPage scene="shields" title={text.title}>
        <Card>
          <EmptyState
            icon={<Icon name="spectator" />}
            title={text.notFound.title}
            description={text.notFound.text}
            action={leaderboard}
          />
        </Card>
      </RankingPage>
    )
  }
  const title = isYou ? text.yours : person ? text.of(person.display_name) : text.title
  return (
    <RankingPage
      scene="shields"
      title={title}
      aside={
        isYou && user.is_guest ? (
          <Card className="space-y-3 p-4 sm:p-6">
            <GuestInvitation redirect={`/jugador/${userId}`} />
            {leaderboard}
          </Card>
        ) : (
          <StandingCard userId={userId} isYou={isYou}>
            {leaderboard}
            {person && !isYou && (
              <PersonActions
                person={{ id: person.id, name: person.display_name }}
                className="border-t border-line pt-4"
              />
            )}
          </StandingCard>
        )
      }
    >
      {/* `key`: another person's list starts from its first page. */}
      <MatchHistory key={userId} query={query} isYou={isYou} />
    </RankingPage>
  )
}
