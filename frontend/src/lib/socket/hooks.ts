/** What screens read from the socket. Server data stays in the client: never copy it into a state. */
import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import type { GameEvent, Move, Seat, View } from '@/lib/engine/contract'
import { dispatch, getSocketState, subscribeToSocket, watchMutationsOf } from './client'
import {
  initialState,
  sameTarget,
  type Failure,
  type Following,
  type Game,
  type NewsMessage,
  type PendingMove,
  type ShownReaction,
  type SocketState,
} from './machine'
import type {
  MoveOrigin,
  QueueStatus,
  Reaction,
  Room,
  Seq,
  ServerChat,
  Uuid,
  WatchTarget,
} from './messages'

/** How the connection is, in the words of a screen. */
export type Connection =
  /** Nothing to connect for, or no session. */
  | 'off'
  /** The first time in this tab. */
  | 'connecting'
  | 'online'
  /** It was lost, or never came. The client is on it. */
  | 'reconnecting'
  /** As before, and the server said that it restarts. */
  | 'restarting'
  /** Another tab or device plays (WS-TAB-1). `tryAgain` is "play here". */
  | 'replaced'
  /** The server refused this tab. `tryAgain` connects again. */
  | 'stopped'
  /** This page is older than the server. `tryAgain` reloads it (WS-VER-2). */
  | 'outdated'

export function connectionOf({ link, attempt, user }: SocketState): Connection {
  switch (link.at) {
    case 'idle':
    case 'signed_out':
      return 'off'
    case 'open':
      return 'online'
    case 'waiting':
      return link.reason === 'server_restart' ? 'restarting' : 'reconnecting'
    case 'connecting':
    case 'greeting':
    case 'signing_in':
      return attempt === 0 && !user ? 'connecting' : 'reconnecting'
    case 'stopped':
      return link.reason === 'replaced' ? 'replaced' : 'stopped'
    case 'outdated':
      return 'outdated'
  }
}

/** One part of the state. The selector must give the same object while nothing changed. */
export function useSocket<Part>(select: (state: SocketState) => Part): Part {
  return useSyncExternalStore(
    subscribeToSocket,
    () => select(getSocketState()),
    () => select(initialState)
  )
}

export const useConnection = () => useSocket(connectionOf)

// The last screen to ask is the one that is followed: there is one target for each tab.
const followers: { target: WatchTarget }[] = []

function followLatest() {
  // Later, so that leaving one screen for another does not follow nothing in between.
  queueMicrotask(() => dispatch({ type: 'follow', target: followers.at(-1)?.target ?? null }))
}

function useFollow(type: WatchTarget['type'], id: Uuid) {
  const queryClient = useQueryClient()
  useEffect(() => {
    watchMutationsOf(queryClient)
    const target: WatchTarget = type === 'game' ? { type, game_id: id } : { type, room_id: id }
    const follower = { target }
    followers.push(follower)
    followLatest()
    return () => {
      followers.splice(followers.indexOf(follower), 1)
      followLatest()
    }
  }, [queryClient, type, id])
}

const LOADING: Following = { status: 'loading' }

/** The button of every dead end: not found, room ended, "play here", "reload". */
export const tryAgain = () => dispatch({ type: 'try_again' })

/** Tries at once while the connection is lost, instead of waiting up to 10 s for the next try. */
export const connectNow = () => dispatch({ type: 'connect_now' })

// ---------------------------------------------------------------------------
// Room
// ---------------------------------------------------------------------------

export interface LiveRoom {
  connection: Connection
  /** `live`, `loading`, `not_found`, or `room_ended` with its reason. */
  following: Following
  /** Null until it arrives. When `game_id` is set the game has started: open it. */
  room: Room | null
}

/** Follows a room while the component is on screen. */
export function useRoom(roomId: Uuid): LiveRoom {
  useFollow('room', roomId)
  const connection = useConnection()
  const following = useSocket(state =>
    sameTarget(state.target, { type: 'room', room_id: roomId }) ? state.following : LOADING
  )
  const room = useSocket(({ room }) => (room?.room_id === roomId ? room : null))
  return { connection, following, room }
}

/** Shows the room that an HTTP request answered with, unless a newer one is here (WS-ROOM-2). */
export const showRoomAnswer = (room: Room) => dispatch({ type: 'room_answer', room })

// ---------------------------------------------------------------------------
// Queue
// ---------------------------------------------------------------------------

/**
 * The matchmaking queue, for the one screen that shows it. On `matched` that screen opens the game
 * (WS-QUEUE-1). `at` is the `performance.now()` when `waited_ms` was right.
 */
export function useQueue(): { status: QueueStatus; at: number } {
  const queryClient = useQueryClient()
  useEffect(() => {
    watchMutationsOf(queryClient)
    dispatch({ type: 'show_queue', shown: true })
    return () => dispatch({ type: 'show_queue', shown: false })
  }, [queryClient])
  return useSocket(state => state.queue)
}

// ---------------------------------------------------------------------------
// News of friends and invitations
// ---------------------------------------------------------------------------

/**
 * Keeps a socket open while `wanted`, on any page (WS-NEWS-1). `onNews` runs once for each message.
 * `onConnected` runs after each `welcome`: what happened before it must be asked over HTTP (WS-NEWS-3).
 */
export function useNews(
  wanted: boolean,
  onNews: (message: NewsMessage) => void,
  onConnected: () => void
) {
  const queryClient = useQueryClient()
  const handlers = useRef({ onNews, onConnected })
  useEffect(() => {
    handlers.current = { onNews, onConnected }
  }, [onNews, onConnected])

  useEffect(() => {
    if (!wanted) return
    let last = getSocketState()
    const stop = subscribeToSocket(() => {
      const before = last
      last = getSocketState()
      if (last.link.at === 'open' && before.link.at !== 'open') handlers.current.onConnected()
      if (last.news && last.news !== before.news) handlers.current.onNews(last.news.message)
    })
    watchMutationsOf(queryClient)
    dispatch({ type: 'want_news', wanted: true })
    return () => {
      stop()
      dispatch({ type: 'want_news', wanted: false })
    }
  }, [queryClient, wanted])
}

// ---------------------------------------------------------------------------
// Game
// ---------------------------------------------------------------------------

export interface LiveGame {
  connection: Connection
  /** `live`, `loading`, `not_found`, or `left` when the person gave up the seat. */
  following: Following
  /** Null until the first snapshot. It stays while the connection is lost. */
  game: Game | null
  /** The move on its way. While there is one, `sendMove` does nothing. */
  pending: PendingMove | null
  /** The last thing that did not happen. It has a new `id` each time. */
  failure: Failure | null
  reactions: ShownReaction[]
}

/** Follows a game while the component is on screen, from a seat or as a spectator. */
export function useGame(gameId: Uuid): LiveGame {
  useFollow('game', gameId)
  const connection = useConnection()
  const isTarget = ({ target }: SocketState) =>
    sameTarget(target, { type: 'game', game_id: gameId })
  const following = useSocket(state => (isTarget(state) ? state.following : LOADING))
  const game = useSocket(({ game }) => (game?.game_id === gameId ? game : null))
  const pending = useSocket(state => state.pending)
  const failure = useSocket(state => state.failure)
  const reactions = useSocket(state => state.reactions)
  return { connection, following, game, pending, failure, reactions }
}

/** Sends a move for the state on screen. Take it from the lookups of `useLegalMoves`. */
export const sendMove = (move: Move) =>
  dispatch({ type: 'move', move, client_move_id: crypto.randomUUID() })

/** Takes the seat back from the bot. Only when the person asks (WS-AWAY-3). */
export const resumePlay = () => dispatch({ type: 'resume_play' })

/** At most one every 3 s: the server ignores more (WS-LIMIT-1). */
export const react = (reaction: Reaction) => dispatch({ type: 'react', reaction })

// ---------------------------------------------------------------------------
// The stream of what happened
// ---------------------------------------------------------------------------

export type GameStep =
  /** One accepted move. Each comes exactly once, in the order of the game. */
  | {
      type: 'move'
      seq: Seq
      origin: MoveOrigin
      events: GameEvent[]
      /** The state right after this move. */
      view: View
      /** False when nobody looks: the tab is hidden. Then do not animate it. */
      watched: boolean
    }
  /** The screen jumped to this state: first load, reconnection, gap. Animate nothing. */
  | { type: 'jump'; seq: Seq; view: View }

/**
 * Calls `onStep` for everything that happens in the followed game, for animations and announcements.
 * It runs outside React's rendering, once for each message, so none is lost when several come at once.
 */
export function useGameSteps(onStep: (step: GameStep) => void) {
  const handler = useRef(onStep)
  useEffect(() => {
    handler.current = onStep
  }, [onStep])

  useEffect(() => {
    let shown = getSocketState().game
    if (shown) handler.current({ type: 'jump', seq: shown.seq, view: shown.view })
    return subscribeToSocket(() => {
      const { game } = getSocketState()
      const last = shown
      shown = game
      if (!game || game.view === last?.view) return
      const { seq, view } = game
      // Only an update adds the one move that comes next and keeps the players as they were.
      const next = game.log.at(-1)
      const isUpdate =
        last?.game_id === game.game_id &&
        last.players === game.players &&
        next?.seq === last.seq + 1
      if (!isUpdate) return handler.current({ type: 'jump', seq, view })
      const watched = document.visibilityState === 'visible'
      handler.current({ type: 'move', ...next, view, watched })
    })
  }, [])
}

const REACTION_MS = 5000

/** What each seat said in the last seconds. */
export function useRecentReactions(reactions: ShownReaction[]): Partial<Record<Seat, Reaction>> {
  const [now, setNow] = useState(() => performance.now())
  const next = Math.min(...reactions.map(({ at }) => at + REACTION_MS).filter(end => end > now))
  useEffect(() => {
    if (next === Infinity) return
    const timer = setTimeout(() => setNow(performance.now()), next - performance.now() + 1)
    return () => clearTimeout(timer)
  }, [next])
  return Object.fromEntries(
    reactions
      .filter(({ at }) => at + REACTION_MS > now)
      .map(({ seat, reaction }) => [seat, reaction])
  )
}

/** Calls `onChat` once for each chat message that comes from now on. For all of them: hooks/useChat. */
export function useChatNews(onChat: (said: ServerChat) => void) {
  const handler = useRef(onChat)
  useEffect(() => {
    handler.current = onChat
  }, [onChat])

  useEffect(() => {
    let last = getSocketState().chat
    return subscribeToSocket(() => {
      const { chat } = getSocketState()
      if (chat === last) return
      last = chat
      if (chat) handler.current(chat.said)
    })
  }, [])
}

/** Calls `onFailure` once for each thing that did not happen from now on. */
export function useFailures(onFailure: (failure: Failure) => void) {
  const handler = useRef(onFailure)
  useEffect(() => {
    handler.current = onFailure
  }, [onFailure])

  useEffect(() => {
    let last = getSocketState().failure
    return subscribeToSocket(() => {
      const { failure } = getSocketState()
      if (failure === last) return
      last = failure
      if (failure) handler.current(failure)
    })
  }, [])
}
