import {
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
  type MutationFunction,
} from '@tanstack/react-query'
import { toast } from 'sonner'
import { t } from '@/i18n/es'
import { api } from '@/lib/api-client'
import {
  API,
  buildFriendRequestsUrl,
  buildFriendsListUrl,
  buildInvitationsUrl,
  type Direction,
} from '@/lib/api-endpoints'
import { toastApiError } from '@/lib/error-handler'
import { queryKeys } from '@/lib/query-keys'
import type { Room, Uuid } from '@/lib/socket/messages'
import type {
  Friend,
  FriendRequest,
  FriendRequestResult,
  Page,
  Profile,
  RoomInvitation,
} from '@/types/friends'
import { useCurrentUser } from './useCurrentUser'
import { useKeepRoom } from './useRooms'

/** Whether the server lets this player have friends: guests may not. False until it is known. */
export const useHasFriends = () => useCurrentUser().data?.is_guest === false

// The socket tells what is new, and after each connection everything is asked again (FriendNews).
// The rest, such as a request that was withdrawn, shows when the player comes back to the tab.
const FRESH = { staleTime: 0, refetchOnWindowFocus: true } as const
/** Who is connected is not news: ask while the list is on screen. */
const PRESENCE_MS = 20_000
/** An invitation ends after an hour with no word from the server (WS-NEWS-4). */
const EXPIRY_MS = 60_000

/** The friends by name, a hundred at a time. `live` keeps up who is connected. */
export function useFriends({ live = false, enabled = true } = {}) {
  const hasFriends = useHasFriends()
  const query = useInfiniteQuery({
    queryKey: queryKeys.friends.list(),
    queryFn: ({ pageParam }) => api.get<Page<Friend>>(buildFriendsListUrl(pageParam)),
    initialPageParam: 1,
    getNextPageParam: ({ page, pages }) => (page < pages ? page + 1 : undefined),
    enabled: hasFriends && enabled,
    ...FRESH,
    refetchInterval: live ? PRESENCE_MS : false,
  })
  return { ...query, friends: query.data?.pages.flatMap(page => page.items) }
}

export function useFriendRequests(direction: Direction, enabled = true) {
  const hasFriends = useHasFriends()
  return useQuery({
    queryKey: queryKeys.friends.requests(direction),
    queryFn: () => api.get<Page<FriendRequest>>(buildFriendRequestsUrl(direction)),
    enabled: hasFriends && enabled,
    ...FRESH,
  })
}

/** The invitations that work now. */
export function useInvitations(direction: Direction, enabled = true) {
  const hasFriends = useHasFriends()
  return useQuery({
    queryKey: queryKeys.friends.invitations(direction),
    queryFn: () => api.get<Page<RoomInvitation>>(buildInvitationsUrl(direction)),
    enabled: hasFriends && enabled,
    ...FRESH,
    refetchInterval: ({ state }) => (state.data?.items.length ? EXPIRY_MS : false),
  })
}

/** How many people wait for an answer of the player. */
export function useWaitingCount(): number {
  const { data: requests } = useFriendRequests('received')
  const { data: invitations } = useInvitations('received')
  return (requests?.total ?? 0) + (invitations?.total ?? 0)
}

export function useFriendCode() {
  const hasFriends = useHasFriends()
  return useQuery({
    queryKey: queryKeys.friends.code(),
    queryFn: () => api.get<{ code: string }>(API.FRIENDS.CODE),
    enabled: hasFriends,
  })
}

export function useRenewFriendCode() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api.post<{ code: string }>(API.FRIENDS.CODE, {}),
    onSuccess: code => queryClient.setQueryData(queryKeys.friends.code(), code),
    onError: error => toastApiError(error, t.friends.failed.renew),
  })
}

/** One toast for each person, also when the socket says the same (WS-NEWS-3). */
export const toastFriend = (name: string, userId: Uuid) =>
  toast.success(t.friends.news.added(name), { id: `friend-${userId}` })

/** A mutation about friends: whatever its end, the lists are asked again. */
function useFriendMutation<Data, Value>(
  mutationFn: MutationFunction<Data, Value>,
  failed: string,
  onSuccess?: (data: Data) => void | Promise<void>
) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn,
    onSuccess,
    onError: error => toastApiError(error, failed),
    onSettled: () => queryClient.invalidateQueries({ queryKey: queryKeys.friends.all }),
  })
}

/** By friend code, or by id for somebody from a shared room or game. */
export function useAskFriend() {
  return useFriendMutation(
    (who: { code: string } | { user_id: Uuid }) =>
      api.post<FriendRequestResult>(API.FRIENDS.REQUESTS, who),
    t.friends.failed.ask,
    ({ player, status }) => {
      if (status === 'friends') toastFriend(player.display_name, player.id)
      else toast.success(t.friends.add.sent(player.display_name))
    }
  )
}

export type RequestAnswer = { person: Profile; answer: 'accept' | 'decline' | 'withdraw' }

export function useAnswerRequest() {
  return useFriendMutation(
    async ({ person, answer }: RequestAnswer) => {
      const { ACCEPT, DECLINE, REQUEST } = API.FRIENDS
      if (answer === 'withdraw') await api.delete(REQUEST(person.id))
      else await api.post<unknown>((answer === 'accept' ? ACCEPT : DECLINE)(person.id), {})
      return { person, answer }
    },
    t.friends.failed.answer,
    ({ person, answer }) => {
      if (answer === 'accept') toastFriend(person.display_name, person.id)
    }
  )
}

export function useRemoveFriend() {
  return useFriendMutation(
    (friend: Profile) => api.delete(API.FRIENDS.FRIEND(friend.id)),
    t.friends.failed.remove
  )
}

export function useInviteFriend(roomId: Uuid) {
  const queryClient = useQueryClient()
  return useFriendMutation(
    (friend: Profile) =>
      api.post<RoomInvitation>(API.FRIENDS.INVITATIONS, { room_id: roomId, user_id: friend.id }),
    t.friends.failed.invite,
    // An invitation of the host lets a removed person back.
    () => void queryClient.invalidateQueries({ queryKey: queryKeys.rooms.removed(roomId) })
  )
}

/**
 * `onEntered` goes to the room. It belongs here and not in `mutate`: the lists are asked again before
 * the callbacks of `mutate` run, the invitation leaves the screen with them, and then they never run.
 */
export function useAcceptInvitation(onEntered: (room: Room) => Promise<void>) {
  const keep = useKeepRoom()
  return useFriendMutation(
    (id: Uuid) => api.post<Room>(API.FRIENDS.ACCEPT_INVITATION(id), {}),
    t.friends.failed.enter,
    room => {
      keep(room)
      return onEntered(room)
    }
  )
}

export function useDeclineInvitation() {
  return useFriendMutation(
    (id: Uuid) => api.post<void>(API.FRIENDS.DECLINE_INVITATION(id), {}),
    t.friends.failed.answer
  )
}
