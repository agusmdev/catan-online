import {
  keepPreviousData,
  useMutation,
  useMutationState,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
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
  /** `part` is what changes. `settings` is what the host saw without it. */
  | { do: 'settings'; part: Partial<RoomSettings>; settings: RoomSettings }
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
      return api.put(ROOMS.SETTINGS(roomId), { ...change.settings, ...change.part })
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

/** For each room with changes on their way: the end of the last one, with the room that it left. */
const queues = new Map<Uuid, Promise<Room | undefined>>()

/**
 * One after the other, also when the page of the room was left meanwhile: of two on their way at once, the
 * server could take the older one last. Not with the `scope` of a mutation, which waits for as long as the
 * tab is hidden.
 */
function sendInOrder(roomId: Uuid, change: RoomChange): Promise<Room> {
  const before = queues.get(roomId) ?? Promise.resolve(undefined)
  const answer = before.then(room =>
    // On what the server has by now: one that it refused must not come back with the next.
    send(roomId, room && change.do === 'settings' ? { ...change, settings: room.settings } : change)
  )
  const after = answer.catch(() => before)
  queues.set(roomId, after)
  void after.then(() => {
    if (queues.get(roomId) === after) queues.delete(roomId)
  })
  return answer
}

export interface RoomControls {
  change: (change: RoomChange) => void
  changeSettings: (part: Partial<RoomSettings>) => void
  /** The newest change on its way. */
  pending: RoomChange | null
  /** The settings of the room, with all that is on its way. */
  settings: RoomSettings
  isSaving: boolean
}

export function useRoomControls({ room_id: roomId, settings: saved }: Room): RoomControls {
  const queryClient = useQueryClient()
  const keep = useKeepRoom()
  const mutationKey = queryKeys.rooms.change(roomId)
  const { mutate, isPending, variables } = useMutation({
    mutationKey,
    mutationFn: (change: RoomChange) => sendInOrder(roomId, change),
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
  const parts = waiting.flatMap(change => (change.do === 'settings' ? change.part : []))
  const settings = parts.reduce<RoomSettings>((all, part) => ({ ...all, ...part }), saved)
  return {
    change: mutate,
    changeSettings: part => mutate({ do: 'settings', part, settings: saved }),
    pending: isPending ? variables : null,
    settings,
    isSaving: parts.length > 0,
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
