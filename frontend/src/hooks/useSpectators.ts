import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { t } from '@/i18n/es'
import { api } from '@/lib/api-client'
import { API } from '@/lib/api-endpoints'
import { toastApiError } from '@/lib/error-handler'
import { queryKeys } from '@/lib/query-keys'
import type { Uuid } from '@/lib/socket/messages'
import type { Spectators, WatchAnswer } from '@/types/spectator'

const LOOK_AGAIN_MS = 10_000
const NOT_STARTED_MS = 4000

/**
 * Who watches a room's game, for the people in it. The socket does not tell, so this asks again now
 * and then while it can change. `version` is the room's, before the start: the setting changes with it.
 */
export function useSpectators(roomId: Uuid, version = 0) {
  return useQuery({
    queryKey: queryKeys.rooms.spectators(roomId, version),
    queryFn: () => api.get<Spectators>(API.ROOMS.SPECTATORS(roomId)),
    placeholderData: keepPreviousData,
    staleTime: 0,
    retry: false,
    // Once the game started, nobody can allow them any more.
    refetchInterval: ({ state }) => (version === 0 && state.data?.allowed ? LOOK_AGAIN_MS : false),
  })
}

export function useAllowSpectators(roomId: Uuid, version = 0) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (allowed: boolean) =>
      api.put<Spectators>(API.ROOMS.SPECTATORS(roomId), { allowed }),
    onSuccess: spectators =>
      queryClient.setQueryData(queryKeys.rooms.spectators(roomId, version), spectators),
    onError: error => toastApiError(error, t.spectator.setting.failed),
  })
}

/** Puts the room in the public list, which also allows spectators, or takes it out. */
export function useMakePublic(roomId: Uuid, version: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (isPublic: boolean) =>
      api.put<Spectators>(API.ROOMS.PUBLIC(roomId), { public: isPublic }),
    onSuccess: spectators =>
      queryClient.setQueryData(queryKeys.rooms.spectators(roomId, version), spectators),
    onError: error => toastApiError(error, t.room.public.setting.failed),
  })
}

export function useRemoveSpectator(roomId: Uuid) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (userId: Uuid) => api.delete(API.ROOMS.SPECTATOR(roomId, userId)),
    onSuccess: (_, userId) =>
      // The server needs a moment to end it. Until the next look, this one is gone here.
      queryClient.setQueryData<Spectators>(
        queryKeys.rooms.spectators(roomId, 0),
        old =>
          old && {
            ...old,
            watching: Math.max(0, old.watching - 1),
            people: old.people?.filter(({ id }) => id !== userId) ?? null,
          }
      ),
    onError: error => toastApiError(error, t.spectator.watchers.removeFailed),
  })
}

/** Asks to watch the game of this code, again and again until it starts. */
export function useWatchRoom(code: string, enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.rooms.watch(code),
    queryFn: () => api.post<WatchAnswer>(API.ROOMS.WATCH, { code }),
    enabled,
    staleTime: 0,
    gcTime: 0,
    retry: false,
    refetchInterval: ({ state }) => (state.data?.opens_in_ms === null ? NOT_STARTED_MS : false),
    refetchIntervalInBackground: true,
  })
}
