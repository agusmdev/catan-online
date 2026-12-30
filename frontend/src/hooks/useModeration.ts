import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { t } from '@/i18n/es'
import { api } from '@/lib/api-client'
import { API, buildGamesListUrl, buildPageUrl } from '@/lib/api-endpoints'
import { toastApiError } from '@/lib/error-handler'
import { queryKeys } from '@/lib/query-keys'
import type { GamesResponse } from '@/types/game'
import type { Block, ReportData } from '@/types/moderation'
import type { Page } from '@/types/ranking'

/** The most that one page may have. */
const PAGE_SIZE = 100

/** Who one can block or report. */
export interface Person {
  id: string
  name: string
}

/** Everybody whom the user blocked, newest first. The server allows 200. A guest blocks nobody. */
export function useBlocks() {
  const { data: user } = useCurrentUser()
  return useQuery({
    queryKey: queryKeys.blocks.list(),
    queryFn: async () => {
      const blocks: Block[] = []
      for (let page = 1, pages = 1; page <= pages; page++) {
        const next = await api.get<Page<Block>>(buildPageUrl(API.BLOCKS.LIST, page, PAGE_SIZE))
        blocks.push(...next.items)
        pages = next.pages
      }
      return blocks
    },
    enabled: user !== undefined && !user.is_guest,
  })
}

/** A block ends a friendship. After it, a request that they sent meanwhile appears. */
function useRefresh() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: queryKeys.blocks.all }),
      queryClient.invalidateQueries({ queryKey: queryKeys.friends.all }),
      // Not only asked again: what they wrote goes away.
      queryClient.resetQueries({ queryKey: queryKeys.chat.all }),
    ])
}

export function useBlock({ id, name }: Person) {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: () => api.put<Block>(API.BLOCKS.PERSON(id), {}),
    onSuccess: () => {
      toast.success(t.moderation.block.done(name))
      return refresh()
    },
    onError: error => toastApiError(error, t.moderation.block.failed),
  })
}

export function useUnblock({ id, name }: Person) {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: () => api.delete(API.BLOCKS.PERSON(id)),
    onSuccess: () => {
      toast.success(t.moderation.unblock.done(name))
      return refresh()
    },
    onError: error => toastApiError(error, t.moderation.unblock.failed),
  })
}

/** The form shows its errors: "already reported" is none. */
export function useReport() {
  return useMutation({ mutationFn: (report: ReportData) => api.post(API.REPORTS, report) })
}

/**
 * The last games that the user played with this person, newest first: also one that goes on, and one
 * that stopped without a winner. One that they left is in it once it ended.
 */
export function useSharedGames(personId: string) {
  return useQuery({
    queryKey: queryKeys.games.list('started'),
    queryFn: () => api.get<GamesResponse>(buildGamesListUrl('started')),
    select: ({ items }) =>
      items.filter(
        ({ started_at, seats }) =>
          // A room that closed before its game has no start.
          started_at !== null && seats.some(({ player }) => player?.id === personId)
      ),
    staleTime: 0,
  })
}
