import {
  keepPreviousData,
  useMutation,
  useMutationState,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import { useRef } from 'react'
import { t } from '@/i18n/es'
import { api } from '@/lib/api-client'
import { API, buildPublicRoomsUrl } from '@/lib/api-endpoints'
import type { Colour, Seat } from '@/lib/engine/contract'
import { isAlreadyPlaying, toastApiError } from '@/lib/error-handler'
import { queryKeys } from '@/lib/query-keys'
import { showRoomAnswer } from '@/lib/socket/hooks'
import type { BotLevel, Room, RoomSettings, Uuid } from '@/lib/socket/messages'
import type { PublicRoomsPage, RemovedPerson, RoomPreview } from '@/types/room'

export const DEFAULT_BOT_LEVEL: BotLevel = 'medium'

/** A new room is for four, on the variable board, and bots may fill it: nobody has to decide first. */
const DEFAULT_SETTINGS: RoomSettings = {
  board: 'variable',
  expansion: null,
  players: 4,
  turn_seconds: 90,
  bots: DEFAULT_BOT_LEVEL,
}

/** The answer shows at once, without waiting for the socket. */
export function useKeepRoom() {
  const queryClient = useQueryClient()
  return (room: Room) => {
    showRoomAnswer(room)
    void queryClient.invalidateQueries({ queryKey: queryKeys.games.all })
    // Who enters as a guest may get another avatar, because somebody there has theirs.
    void queryClient.invalidateQueries({ queryKey: queryKeys.users.me() })
  }
}

/** `isPlaying`: refused, because they are in a game. The screen leads there instead of a toast. */
export function useCreateRoom() {
  const keep = useKeepRoom()
  const queryClient = useQueryClient()
  const create = useMutation({
    mutationFn: () => api.post<Room>(API.ROOMS.CREATE, DEFAULT_SETTINGS),
    onSuccess: keep,
    onError: error => {
      if (!isAlreadyPlaying(error)) return toastApiError(error, t.room.start.create.failed)
      // The game may have begun since this page asked for the list.
      return queryClient.invalidateQueries({ queryKey: queryKeys.games.all })
    },
  })
  return { ...create, isPlaying: isAlreadyPlaying(create.error) }
}

/** Nothing tells when a room opens or fills up, so the list asks again while somebody looks at it. */
const LOOK_AGAIN_MS = 10_000

/** The public rooms of others: those with a place to play, or `started`, the games to watch. */
export function usePublicRooms(started: boolean, size: number) {
  return useQuery({
    queryKey: queryKeys.rooms.public(started, size),
    queryFn: () => api.get<PublicRoomsPage>(buildPublicRoomsUrl(started, size)),
    placeholderData: keepPreviousData,
    staleTime: 0,
    refetchInterval: LOOK_AGAIN_MS,
    refetchOnWindowFocus: true,
  })
}

/** Who invites. A wrong code counts against the limit, so it is asked once. */
export function useRoomPreview(code: string, enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.rooms.preview(code),
    queryFn: () => api.post<RoomPreview>(API.ROOMS.PREVIEW, { code }),
    enabled,
    staleTime: 0,
    retry: false,
  })
}

/** The people whom a host took out of the room. Only the host may ask. */
export function useRemovedPeople(roomId: Uuid) {
  return useQuery({
    queryKey: queryKeys.rooms.removed(roomId),
    queryFn: () => api.get<RemovedPerson[]>(API.ROOMS.REMOVED(roomId)),
    staleTime: 0,
  })
}

export function useLetBack(roomId: Uuid) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (userId: Uuid) => api.delete(API.ROOMS.LET_BACK(roomId, userId)),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.rooms.removed(roomId) }),
    onError: error => toastApiError(error, t.room.failed.letBack),
  })
}

/** The screen shows why it failed: each reason has its own way on. */
export function useJoinRoom() {
  const keep = useKeepRoom()
  return useMutation({
    mutationFn: (code: string) => api.post<Room>(API.ROOMS.JOIN, { code }),
    onSuccess: keep,
  })
}

/** Play again with the same people. The first to ask makes the room, the others enter it. */
export function useRematch(gameId: Uuid) {
  const keep = useKeepRoom()
  return useMutation({
    mutationFn: () => api.post<Room>(API.ROOMS.REMATCH(gameId), {}),
    onSuccess: keep,
    onError: error => toastApiError(error, t.end.rematch.failed),
  })
}

/** Everything that changes a room and answers with it. */
export type RoomChange =
  | { do: 'seat'; seat: Seat }
  | { do: 'colour'; colour: Colour }
  | { do: 'ready'; ready: boolean }
  | { do: 'settings'; settings: RoomSettings }
  | { do: 'host'; user_id: Uuid }
  | { do: 'addBot'; seat: Seat; level: BotLevel }
  | { do: 'removeBot'; seat: Seat }
  | { do: 'remove'; user_id: Uuid }
  | { do: 'start' }

function send(roomId: Uuid, change: RoomChange): Promise<Room> {
  const { ROOMS } = API
  switch (change.do) {
    case 'seat':
      return api.put(ROOMS.SEAT(roomId), { seat: change.seat })
    case 'colour':
      return api.put(ROOMS.COLOUR(roomId), { colour: change.colour })
    case 'ready':
      return api.put(ROOMS.READY(roomId), { ready: change.ready })
    case 'settings':
      return api.put(ROOMS.SETTINGS(roomId), change.settings)
    case 'host':
      return api.put(ROOMS.HOST(roomId), { user_id: change.user_id })
    case 'addBot':
      return api.put(ROOMS.BOT(roomId, change.seat), { level: change.level })
    case 'removeBot':
      return api.delete(ROOMS.BOT(roomId, change.seat))
    case 'remove':
      return api.delete(ROOMS.PLAYER(roomId, change.user_id))
    case 'start':
      return api.post(ROOMS.START(roomId), {})
  }
}

export interface RoomControls {
  change: (change: RoomChange) => void
  /** The newest change on its way. */
  pending: RoomChange | null
  /** The newest settings on their way, also when another change came after them. */
  settings: RoomSettings | null
}

export function useRoomControls(roomId: Uuid): RoomControls {
  const queryClient = useQueryClient()
  const keep = useKeepRoom()
  const mutationKey = queryKeys.rooms.change(roomId)
  // One after the other: of two on their way at once, the server could take the older one last. Not with
  // the `scope` of a mutation, which waits for as long as the tab is hidden.
  const last = useRef<Promise<unknown>>(Promise.resolve())
  const { mutate, isPending, variables } = useMutation({
    mutationKey,
    mutationFn: (change: RoomChange) => {
      const answer = last.current.then(() => send(roomId, change))
      last.current = answer.catch(() => undefined)
      return answer
    },
    onSuccess: (room, change) => {
      keep(room)
      if (change.do === 'remove') {
        void queryClient.invalidateQueries({ queryKey: queryKeys.rooms.removed(roomId) })
      }
    },
    onError: (error, change) => toastApiError(error, t.room.failed[change.do]),
  })
  const waiting = useMutationState({
    filters: { mutationKey, status: 'pending' },
    select: ({ state }) => state.variables as RoomChange,
  })
  const newest = waiting.filter(change => change.do === 'settings').at(-1)
  return {
    change: mutate,
    pending: isPending ? variables : null,
    settings: newest?.settings ?? null,
  }
}

/** Leaves the room, or closes it for everybody. Then `onDone` goes somewhere else. */
export function useExitRoom(roomId: Uuid, onDone: () => void) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (how: 'leave' | 'close') =>
      how === 'close'
        ? api.delete(API.ROOMS.DETAIL(roomId))
        : api.post<void>(API.ROOMS.LEAVE(roomId), {}),
    onSuccess: () => {
      onDone()
      void queryClient.invalidateQueries({ queryKey: queryKeys.games.all })
    },
    onError: (error, how) => toastApiError(error, t.room.failed[how]),
  })
}
