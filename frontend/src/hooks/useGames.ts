import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { toast } from 'sonner'
import type { Person } from '@/hooks/useModeration'
import { t } from '@/i18n/es'
import { api } from '@/lib/api-client'
import { API, buildGamesListUrl, type GamesList } from '@/lib/api-endpoints'
import { toastApiError } from '@/lib/error-handler'
import { queryKeys } from '@/lib/query-keys'
import type { GamesResponse, LeftGame } from '@/types/game'

/** The player's own games: the ones to go back to, or the last ones that ended. */
export function useGames(list: GamesList) {
  return useQuery({
    queryKey: queryKeys.games.list(list),
    queryFn: () => api.get<GamesResponse>(buildGamesListUrl(list)),
    // A turn passes while the player is away: ask again when they come back.
    staleTime: 0,
    refetchOnWindowFocus: true,
  })
}

/** Gives up the seat in a running game for good, and goes home, where `people` can be reported. */
export function useLeaveGame(gameId: string, people: Person[]) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api.post<LeftGame>(API.GAMES.LEAVE(gameId), {}),
    onSuccess: ({ counts_as_loss }) => {
      const text = t.matchmaking.leaveGame
      toast.info(counts_as_loss ? text.lost : text.left)
      // The home page must not show it for a moment as a game to go back to.
      queryClient.setQueryData<GamesResponse>(
        queryKeys.games.list('open'),
        games => games && { ...games, items: games.items.filter(({ id }) => id !== gameId) }
      )
      void navigate({ to: '/home', state: { leftBehind: { gameId, people } } })
      void queryClient.invalidateQueries({ queryKey: queryKeys.games.all })
    },
    onError: error => toastApiError(error, t.matchmaking.leaveGame.failed),
  })
}
