import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api-client'
import { API, buildPageUrl } from '@/lib/api-endpoints'
import { queryKeys } from '@/lib/query-keys'
import type {
  GameRatingChange,
  LeaderboardEntry,
  LeaderboardPlace,
  Match,
  Page,
  Rating,
} from '@/types/ranking'

const PAGE_SIZE = 20

/** A list that grows page by page. `idOf` drops what moved to a later page between two requests. */
function usePages<Item>(queryKey: readonly string[], path: string, idOf: (item: Item) => string) {
  return useInfiniteQuery({
    queryKey,
    queryFn: ({ pageParam }) => api.get<Page<Item>>(buildPageUrl(path, pageParam, PAGE_SIZE)),
    initialPageParam: 1,
    getNextPageParam: ({ page, pages }) => (page < pages ? page + 1 : undefined),
    select: ({ pages }) => [
      ...new Map(pages.flatMap(({ items }) => items).map(item => [idOf(item), item])).values(),
    ],
    // A game may have ended since the last visit.
    staleTime: 0,
  })
}

/** The players with enough ranked games, best first. */
export const useLeaderboard = () =>
  usePages<LeaderboardEntry>(
    queryKeys.ranking.leaderboard(),
    API.RATINGS.LEADERBOARD,
    ({ player }) => player.id
  )

/** The finished games of a person, newest first. */
export const useMatches = (userId: string) =>
  usePages<Match>(
    queryKeys.ranking.matches(userId),
    API.USERS.MATCHES(userId),
    ({ game }) => game.id
  )

/** The rating of a person, their place, and what their last ranked game did to it. */
export function useStanding(userId: string) {
  return useQuery({
    queryKey: queryKeys.ranking.standing(userId),
    queryFn: async () => {
      const [{ rating }, place, changes] = await Promise.all([
        api.get<Rating>(API.RATINGS.DETAIL(userId)),
        api.get<LeaderboardPlace>(API.RATINGS.PLACE(userId)),
        api.get<Page<GameRatingChange>>(buildPageUrl(API.RATINGS.CHANGES(userId), 1, 1)),
      ])
      return { rating, ...place, lastChange: changes.items[0] ?? null }
    },
    staleTime: 0,
  })
}

export type Standing = NonNullable<ReturnType<typeof useStanding>['data']>
