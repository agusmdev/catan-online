import { useEffect, useMemo } from 'react'
import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { api, ApiError } from '@/lib/api-client'
import { API, buildReplayUrl } from '@/lib/api-endpoints'
import { queryKeys } from '@/lib/query-keys'
import type { GameStatistics, ReplayPage } from '@/types/finished-game'

/** A finished game never changes, and a refusal does not either. */
const FOREVER = {
  staleTime: Infinity,
  retry: (failures: number, error: Error) =>
    failures < 1 && !(error instanceof ApiError && error.status >= 400 && error.status < 500),
}

export function useGameStatistics(gameId: string) {
  return useQuery({
    queryKey: queryKeys.games.statistics(gameId),
    queryFn: () => api.get<GameStatistics>(API.GAMES.STATISTICS(gameId)),
    ...FOREVER,
  })
}

/**
 * Every step of a finished game. They come in pages, from the start: `steps` has those that are
 * here, so the replay can begin while the rest loads. `error` is about the first page; when a later
 * one fails, `stalled` is true and `retry` goes on from there.
 */
export function useReplay(gameId: string) {
  const query = useInfiniteQuery({
    queryKey: queryKeys.games.replay(gameId),
    queryFn: ({ pageParam }) => api.get<ReplayPage>(buildReplayUrl(gameId, pageParam)),
    initialPageParam: 0,
    getNextPageParam: ({ steps, last_seq }) => {
      const last = steps.at(-1)
      return last && last.seq < last_seq ? last.seq + 1 : undefined
    },
    // Hundreds of views that never change: comparing them with the old ones is only work.
    structuralSharing: false,
    ...FOREVER,
  })
  const { data, hasNextPage, isFetching, isFetchNextPageError, fetchNextPage, refetch } = query
  useEffect(() => {
    if (hasNextPage && !isFetching && !isFetchNextPageError) void fetchNextPage()
  }, [hasNextPage, isFetching, isFetchNextPageError, fetchNextPage])

  const steps = useMemo(() => data?.pages.flatMap(page => page.steps) ?? [], [data])
  return {
    steps,
    lastSeq: data?.pages[0].last_seq ?? 0,
    error: data ? null : query.error,
    stalled: isFetchNextPageError,
    retry: () => void (data ? fetchNextPage() : refetch()),
  }
}
