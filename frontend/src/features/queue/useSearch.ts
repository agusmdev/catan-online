import { useEffect, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useGames } from '@/hooks/useGames'
import { t } from '@/i18n/es'
import { api, ApiError } from '@/lib/api-client'
import { API } from '@/lib/api-endpoints'
import { getAuthToken } from '@/lib/auth'
import { isAlreadyPlaying, toastApiError } from '@/lib/error-handler'
import { queryKeys } from '@/lib/query-keys'
import { getSocketState, subscribeToSocket } from '@/lib/socket/client'
import { useConnection, useQueue, useSocket, type Connection } from '@/lib/socket/hooks'
import type { SocketState } from '@/lib/socket/machine'
import type { QueueStatus, Uuid } from '@/lib/socket/messages'
import type { GamesResponse } from '@/types/game'

/** The socket tells what an HTTP answer changed at once, or up to 1 s later (WS-QUEUE-3). */
const NEWS_MS = 3000

/** Waits until the socket says so too, so that a button stays busy until the screen changes. */
function untilSocket(isDone: (state: SocketState) => boolean): Promise<void> {
  return new Promise(resolve => {
    const finish = () => {
      stop()
      clearTimeout(timer)
      resolve()
    }
    const stop = subscribeToSocket(() => {
      if (isDone(getSocketState())) finish()
    })
    const timer = setTimeout(finish, NEWS_MS)
    if (isDone(getSocketState())) finish()
  })
}

/** The request to join that is on its way, so that leaving never overtakes it. */
let joining: Promise<unknown> | null = null

async function join() {
  const request = api.post(API.QUEUE, {})
  joining = request
  try {
    await request
  } finally {
    joining = null
  }
  await untilSocket(({ queue }) => queue.status.type !== 'idle')
}

async function leave() {
  await api.delete(API.QUEUE)
  await untilSocket(({ queue }) => queue.status.type !== 'waiting')
}

/**
 * Whoever walks away inside the app stops searching: no screen there would open the game
 * (WS-QUEUE-1), and a ranked game that nobody sees is lost. A reload keeps the place.
 */
function useLeaveWithThePage() {
  useEffect(
    () => () => {
      const isWaiting = getSocketState().queue.status.type === 'waiting'
      if (!isWaiting && !joining) return
      void Promise.resolve(joining)
        // Who signed out has no session to ask with. The server lets them go after a minute.
        .then(() => (getAuthToken() ? api.delete(API.QUEUE) : undefined))
        .catch(() => undefined)
    },
    []
  )
}

export type Search = {
  connection: Connection
  search: () => void
  stop: () => void
  isBusy: boolean
} & (
  | { at: 'loading' }
  /**
   * Not searching. `ended`: a search stopped and the player did not ask for it here. `waitUntil`: they
   * abandoned ranked games, and may search again at this `Date.now()`.
   */
  | {
      at: 'ready'
      ended: 'lost' | 'elsewhere' | null
      roomId: Uuid | null
      waitUntil: number | null
    }
  | { at: 'waiting'; waited: { ms: number; at: number } }
  /** Matched: open the game. */
  | { at: 'found'; gameId: Uuid }
  /** They play already, and come from somewhere else. */
  | { at: 'playing'; gameId: Uuid }
)

interface Seen {
  status: QueueStatus
  user: SocketState['user']
}

export function useSearch(): Search {
  const { status, at } = useQueue()
  const connection = useConnection()
  const user = useSocket(state => state.user)
  const queryClient = useQueryClient()
  const open = useGames('open')
  useLeaveWithThePage()
  const [waitUntil, setWaitUntil] = useState<number | null>(null)

  const joins = useMutation({
    mutationFn: join,
    onError: async error => {
      if (isAlreadyPlaying(error)) {
        await queryClient.invalidateQueries({ queryKey: queryKeys.games.all })
        const games = queryClient.getQueryData<GamesResponse>(queryKeys.games.list('open'))
        // Then the screen leads to the game. It cannot if the list did not come.
        if (games?.items.some(({ status }) => status === 'running')) return
      }
      if (error instanceof ApiError && error.code === 'ranked_wait' && error.waitSeconds) {
        setWaitUntil(Date.now() + error.waitSeconds * 1000)
        return // The page says why, and how long.
      }
      toastApiError(error, t.matchmaking.searchFailed)
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.games.all }),
  })
  const leaves = useMutation({
    mutationFn: leave,
    onError: error => toastApiError(error, t.matchmaking.waiting.leaveFailed),
  })

  // What `welcome` said is only sure right after it: on a socket that was open before this page, the
  // game may be over or left by now, so the list of games has to confirm it. After a reload the
  // socket is often faster than this page too. A new `welcome` always brings a new `user`.
  const [first] = useState(user)
  const [seen, setSeen] = useState<Seen>({ status, user })
  const [ended, setEnded] = useState<'lost' | 'elsewhere' | null>(null)
  const [missed, setMissed] = useState<Uuid | null>(null)
  if (seen.status !== status || seen.user !== user) {
    setSeen({ status, user })
    if (status.type === 'waiting') setEnded(null)
    else if (status.type === 'idle' && seen.status.type === 'waiting') {
      const cameBack = seen.user !== user
      // WS-QUEUE-1: it was offline when the game was found.
      if (cameBack && user?.game_id) setMissed(user.game_id)
      else if (cameBack) setEnded('lost')
      else if (!leaves.isPending) setEnded('elsewhere')
    }
  }

  const base = {
    connection,
    search: () => {
      setEnded(null)
      joins.mutate()
    },
    stop: () => leaves.mutate(),
    isBusy: joins.isPending || leaves.isPending,
  }

  if (status.type === 'matched') return { ...base, at: 'found', gameId: status.game_id }
  if (missed) return { ...base, at: 'found', gameId: missed }
  if (status.type === 'waiting') {
    return { ...base, at: 'waiting', waited: { ms: status.waited_ms, at } }
  }
  if (!user && connection !== 'reconnecting' && connection !== 'restarting') {
    return { ...base, at: 'loading' }
  }

  const games = open.data?.items ?? []
  const running = games.find(game => game.status === 'running')
  const welcomed = user?.game_id ?? null
  const isOld = user === first && !open.isFetchedAfterMount
  const refused = isAlreadyPlaying(joins.error)
  if ((welcomed || refused) && open.isFetching && (!running || isOld)) {
    return { ...base, at: 'loading' }
  }
  if ((welcomed || refused) && running) return { ...base, at: 'playing', gameId: running.id }
  const roomId = games.find(game => game.status === 'lobby')?.id ?? null
  return { ...base, at: 'ready', ended, roomId, waitUntil }
}
