import { useCallback, useEffect, useRef } from 'react'
import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { t } from '@/i18n/es'
import { api } from '@/lib/api-client'
import { API, buildChatUrl } from '@/lib/api-endpoints'
import { toastApiError } from '@/lib/error-handler'
import { queryKeys } from '@/lib/query-keys'
import { useChatNews, useGameSteps } from '@/lib/socket/hooks'
import type { ChatMessage, Room } from '@/lib/socket/messages'
import type { Page } from '@/types/ranking'

/** Oldest first, and each message once: HTTP and the socket both bring it (WS-TALK-2). */
function join(known: ChatMessage[] = [], more: ChatMessage[]): ChatMessage[] {
  const byId = new Map([...known, ...more].map(message => [message.id, message]))
  return [...byId.values()].sort((a, b) => a.sent_at - b.sent_at || (a.id < b.id ? -1 : 1))
}

const add = (queryClient: QueryClient, gameId: string, message: ChatMessage) =>
  queryClient.setQueryData<ChatMessage[]>(queryKeys.chat.game(gameId), known =>
    join(known, [message])
  )

/**
 * The last 100 messages of a room and its game, oldest first, and every new one. Null: there is no
 * chat here. The socket keeps nothing for who was away, so `room` and each new snapshot of a game ask
 * again: `room` is what the server sent last about a waiting room.
 */
export function useChat(gameId: string | null, room?: Room) {
  const queryClient = useQueryClient()
  const queryKey = queryKeys.chat.game(gameId ?? '')
  useChatNews(({ game_id, message }) => {
    if (game_id === gameId) add(queryClient, game_id, message)
  })
  const askAgain = useCallback(() => {
    const queryKey = queryKeys.chat.game(gameId ?? '')
    // A request from before may miss what was written while this browser was away.
    void queryClient
      .cancelQueries({ queryKey })
      .then(() => queryClient.invalidateQueries({ queryKey }))
  }, [queryClient, gameId])
  useGameSteps(step => {
    if (gameId && step.type === 'jump') askAgain()
  })
  const shown = useRef(room)
  useEffect(() => {
    if (shown.current === room) return
    shown.current = room
    askAgain()
  }, [room, askAgain])
  return useQuery({
    queryKey,
    queryFn: async () => {
      const read = () => queryClient.getQueryData<ChatMessage[]>(queryKey) ?? []
      const before = new Set(read().map(message => message.id))
      const { items } = await api.get<Page<ChatMessage>>(buildChatUrl(gameId ?? ''))
      // The answer counts: it has nothing of a person who was blocked. Only what came over the
      // socket meanwhile may be missing in it.
      return join(
        items,
        read().filter(message => !before.has(message.id))
      )
    },
    enabled: gameId !== null,
    // Whoever comes back to the page or to the tab may have missed something, or blocked somebody.
    staleTime: 0,
    refetchOnWindowFocus: true,
  })
}

export function useSendChat(gameId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (text: string) => api.post<ChatMessage>(API.GAMES.CHAT(gameId), { text }),
    onSuccess: message => add(queryClient, gameId, message),
    onError: error => toastApiError(error, t.chat.sendFailed),
  })
}
