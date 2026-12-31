/**
 * The browser's side of contracts/socket.md as a state machine: `step` takes what is known and one
 * thing that happened, and gives what is known now and what to do. It touches no socket, clock,
 * storage or React; client.ts does that. The numbers of the rules are beside the code that obeys them.
 */
import type { GameEvent, Move, Seat, View } from '@/lib/engine/contract'
import type {
  ClientMessage,
  ClientMove,
  CloseReason,
  Clocks,
  GameOutcome,
  GamePlayer,
  MoveOrigin,
  ProtocolVersion,
  QueueStatus,
  Reaction,
  Rejection,
  Room,
  Seq,
  ServerChat,
  ServerError,
  ServerFriendAdded,
  ServerFriendRequest,
  ServerMessage,
  ServerSeatSnapshot,
  ServerSeatUpdate,
  ServerSpectatorSnapshot,
  ServerSpectatorUpdate,
  ServerRoomEnded,
  ServerRoomInvitation,
  ServerRoomInvitationEnded,
  Uuid,
  WatchTarget,
} from './messages'

/** The version of this build. `tsc` fails here when the contract moves on (WS-VER-3). */
export const PROTOCOL: ProtocolVersion = 3

const SECOND = 1000
const FIRST_WAIT = 0.5 * SECOND // WS-CONN-1
const LONGEST_WAIT = 10 * SECOND // WS-CONN-1
const STEADY = 30 * SECOND // WS-CONN-1
const SILENCE = 15 * SECOND // WS-CONN-2
const PONG = 5 * SECOND // WS-CONN-2
const ANSWER = 10 * SECOND // WS-CONN-2
/** Not in the contract: a handshake can hang for minutes, so it gets the time of an answer. */
const OPENING = ANSWER
const WATCH_AGAIN = 1 * SECOND // WS-WATCH-5
const MOVE_AGAIN = [1 * SECOND, 2 * SECOND, 4 * SECOND] // WS-MOVE-8
/** The close code for a frame over the server's hard limit (WS-CLOSE-1). */
const TOO_BIG = 1009
const RESTARTS_BEFORE_RELOAD = 5 // WS-VER-2
const LOG_LENGTH = 400
const REACTIONS_KEPT = 20

// ---------------------------------------------------------------------------
// What is known
// ---------------------------------------------------------------------------

export type Link =
  /** Nothing on screen needs the server. */
  | { at: 'idle' }
  /** Waits until a token is stored, by any tab (WS-AUTH-4). */
  | { at: 'signed_out' }
  | { at: 'connecting'; token: string }
  /** `hello` is sent and `welcome` has not come. */
  | { at: 'greeting'; token: string }
  | { at: 'open'; token: string; since: number }
  /** Connects again when `due.connect` comes, or when asked to, but not before `notBefore`. */
  | { at: 'waiting'; reason: CloseReason | null; notBefore: number }
  /** The session ended. A sign-in may be in flight: wait for it (WS-AUTH-4). */
  | { at: 'signing_in'; token: string }
  /** Only the person can go on: "play here" (WS-CLOSE-2). */
  | { at: 'stopped'; reason: CloseReason }
  /** A reload did not help, or cannot be tried: only a button (WS-VER-2). */
  | { at: 'outdated' }

/** How the thing on screen is being followed. */
export type Following =
  /** Nothing is followed. */
  | { status: 'none' }
  /** Asked for, and nothing has come yet. */
  | { status: 'loading' }
  | { status: 'live' }
  /** Final. The server never says whether it exists (WS-WATCH-5). */
  | { status: 'not_found' }
  /** The person left this game for good (WS-WATCH-2). */
  | { status: 'left' }
  | { status: 'room_ended'; reason: ServerRoomEnded['reason'] }

/** One accepted move, as this viewer saw it. */
export interface LoggedMove {
  seq: Seq
  origin: MoveOrigin
  events: GameEvent[]
}

export interface Game {
  game_id: Uuid
  /** The state on screen. */
  seq: Seq
  ranked: boolean
  view: View
  clocks: Clocks
  /** `performance.now()` when `clocks` arrived. With it, any time of the server becomes one of here (WS-CLOCK-1). */
  arrivedAt: number
  players: GamePlayer[]
  /** The latest moves, oldest first. There may be a hole before the ones of a snapshot. */
  log: LoggedMove[]
  /** Null while the game goes on. Trust it, not the phase: a stopped game keeps its phase (WS-END-1). */
  outcome: GameOutcome | null
  /** How far behind a spectator is. 0 for a player. */
  delay_ms: number
}

export type NewsMessage =
  | ServerFriendRequest
  | ServerFriendAdded
  | ServerRoomInvitation
  | ServerRoomInvitationEnded

export interface PendingMove {
  message: ClientMove
  /** Answers that were not final, over all connections (WS-MOVE-8). */
  failures: number
  /** The `seq` it got, once accepted. It stays pending until the screen shows it (WS-MOVE-3). */
  accepted: Seq | null
}

/** Something the person asked for that did not happen. `id` is new for each. */
export interface Failure {
  id: number
  /** Null for `resume_play`. */
  move: Move | null
  /** `gave_up`: four answers that were not final (WS-MOVE-8). */
  why: Rejection | { type: 'request'; code: ServerError['code'] } | { type: 'gave_up' }
}

export interface ShownReaction {
  id: number
  seat: Seat
  reaction: Reaction
  /** `performance.now()` when it arrived. */
  at: number
}

type Timer =
  /** End of the wait before connecting. */
  | 'connect'
  | 'opening'
  | 'silence'
  | 'pong'
  | 'watch_answer'
  | 'watch_again'
  | 'move_answer'
  | 'move_again'
  /** An accepted move must show. */
  | 'move_shown'

export interface SocketState {
  link: Link
  /** The stored session token, kept up to date by the client. */
  token: string | null
  /** Connections in a row that did not get anywhere (WS-CONN-1). */
  attempt: number
  /** `server_restart` in a row with no `welcome` (WS-VER-2). */
  restarts: number
  /** From the last `welcome`. */
  user: { user_id: Uuid; room_id: Uuid | null; game_id: Uuid | null } | null
  queue: { status: QueueStatus; at: number }
  /** Whether this tab shows the queue (WS-QUEUE-1). */
  showsQueue: boolean
  /** Whether this tab keeps a socket for news of friends, whatever is on screen (WS-NEWS-1). */
  wantsNews: boolean
  /** The latest news. It has a new `id` each time. */
  news: { id: number; message: NewsMessage } | null
  target: WatchTarget | null
  following: Following
  /** Every `watch` without an answer, oldest first. While there is one, updates are ignored. */
  watches: WatchTarget[]
  room: Room | null
  game: Game | null
  pending: PendingMove | null
  failure: Failure | null
  reactions: ShownReaction[]
  /** The latest chat message. It has a new `id` each time. */
  chat: { id: number; said: ServerChat } | null
  /** Times of `performance.now()`. */
  due: Partial<Record<Timer, number>>
  /** For the ids of failures, reactions, news and chat messages. */
  count: number
}

export const initialState: SocketState = {
  link: { at: 'idle' },
  token: null,
  attempt: 0,
  restarts: 0,
  user: null,
  queue: { status: { type: 'idle' }, at: 0 },
  showsQueue: false,
  wantsNews: false,
  news: null,
  target: null,
  following: { status: 'none' },
  watches: [],
  room: null,
  game: null,
  pending: null,
  failure: null,
  reactions: [],
  chat: null,
  due: {},
  count: 0,
}

// ---------------------------------------------------------------------------
// What happens, and what to do
// ---------------------------------------------------------------------------

export type Input =
  // From the app
  | { type: 'follow'; target: WatchTarget | null }
  | { type: 'show_queue'; shown: boolean }
  | { type: 'want_news'; wanted: boolean }
  | { type: 'move'; move: Move; client_move_id: Uuid }
  | { type: 'resume_play' }
  | { type: 'react'; reaction: Reaction }
  /** The button of `not_found`, `room_ended`, "play here" or "reload". */
  | { type: 'try_again' }
  /** A room in the answer of an HTTP request (WS-ROOM-2). */
  | { type: 'room_answer'; room: Room }
  // From the browser
  | { type: 'token'; token: string | null }
  | { type: 'opened' }
  | { type: 'message'; message: ServerMessage }
  /** The socket closed, or never opened. `code` is the one of the WebSocket. */
  | { type: 'closed'; code?: number }
  /** A time in `due` may have come. */
  | { type: 'tick' }
  /** The tab is shown again, or the network changed. */
  | { type: 'wake' }
  /** Do not wait for the next try. */
  | { type: 'connect_now' }
  /** No sign-in is in flight any more. */
  | { type: 'sign_in_settled' }

export type Effect =
  /** Replaces the socket there was. */
  | { do: 'open' }
  | { do: 'close' }
  | { do: 'send'; message: ClientMessage }
  /** Answer with `sign_in_settled`. */
  | { do: 'await_sign_in' }
  /** The session ended: forget its token, which shows the login. */
  | { do: 'forget_token'; token: string }
  /** By itself, if lib/reload.ts lets it, or because the person pressed the button. */
  | { do: 'reload'; asked: boolean }

export interface Now {
  /** `performance.now()` */
  now: number
  /** From 0 to 1. */
  random: number
}

export interface Step {
  state: SocketState
  effects: Effect[]
}

export const sameTarget = (a: WatchTarget | null, b: WatchTarget | null) =>
  a === b || (!!a && !!b && a.type === b.type && targetId(a) === targetId(b))
const targetId = (target: WatchTarget) => (target.type === 'game' ? target.game_id : target.room_id)

const UUID = /^[\da-f]{8}(-[\da-f]{4}){3}-[\da-f]{12}$/i
/** False for an id from a mistyped address: the server could not even read the message. */
const canExist = (target: WatchTarget) => UUID.test(targetId(target))

export function step(before: SocketState, input: Input, { now, random }: Now): Step {
  // A draft of the first level. Everything below is replaced, never changed in place.
  const s: SocketState = { ...before, due: { ...before.due } }
  const effects: Effect[] = []
  const send = (message: ClientMessage) => effects.push({ do: 'send', message })
  const isOpen = () => s.link.at === 'open'
  const needsSocket = () => s.target !== null || s.showsQueue || s.wantsNews

  // --- Connection ----------------------------------------------------------

  /** Timers of one connection. The wait before a move is sent again outlives it (WS-MOVE-8). */
  function endConnection() {
    s.due = s.due.move_again === undefined ? {} : { move_again: s.due.move_again }
    s.watches = []
    effects.push({ do: 'close' })
  }

  function connect() {
    endConnection()
    if (!needsSocket()) s.link = { at: 'idle' }
    else if (!s.token) s.link = { at: 'signed_out' }
    else {
      s.link = { at: 'connecting', token: s.token }
      s.due.opening = now + OPENING
      effects.push({ do: 'open' })
    }
  }

  /** WS-CONN-1 */
  function reconnect(reason: CloseReason | null = null, retryAfter = 0) {
    if (s.link.at === 'open' && now - s.link.since >= STEADY) s.attempt = 0
    const wait = Math.min(LONGEST_WAIT, FIRST_WAIT * 2 ** s.attempt)
    s.attempt = Math.min(s.attempt + 1, 10)
    endConnection()
    if (!needsSocket()) {
      s.link = { at: 'idle' }
      return
    }
    s.link = { at: 'waiting', reason, notBefore: now + retryAfter }
    s.due.connect = now + Math.max(retryAfter, wait * (0.8 + 0.4 * random))
  }

  /**
   * WS-CONN-1: the person pressed the button, or the browser found a network. The next wait stays
   * as long as it was, in case this try fails too.
   */
  function connectNow() {
    if (s.link.at !== 'waiting') return
    if (now >= s.link.notBefore) connect()
    else s.due.connect = s.link.notBefore
  }

  /** WS-VER-2: once by itself, then only with a button. */
  function reload() {
    endConnection()
    s.link = { at: 'outdated' }
    dropMove() // This page cannot send it any more.
    effects.push({ do: 'reload', asked: false })
  }

  function stop(reason: CloseReason) {
    endConnection()
    dropMove() // WS-MOVE-3
    s.link = { at: 'stopped', reason }
  }

  /** WS-CLOSE-1, WS-CLOSE-2 */
  function closing({ reason, action, retry_after_ms }: ServerMessage & { type: 'closing' }) {
    const token = 'token' in s.link ? s.link.token : ''
    if (reason === 'server_restart' && !isOpen()) s.restarts += 1
    switch (action) {
      case 'reload':
        return reload()
      case 'sign_in': // WS-AUTH-4
        endConnection()
        s.link = { at: 'signing_in', token }
        effects.push({ do: 'await_sign_in' })
        return
      case 'stop':
        return stop(reason)
      default: // `reconnect`, and any action this build does not know (WS-VER-3)
        if (s.restarts >= RESTARTS_BEFORE_RELOAD) return reload()
        return reconnect(reason, retry_after_ms)
    }
  }

  function welcome(message: ServerMessage & { type: 'welcome' }) {
    if (s.link.at !== 'greeting') return
    if (s.user && s.user.user_id !== message.user_id) forget() // Another person signed in here.
    s.link = { at: 'open', token: s.link.token, since: now }
    delete s.due.opening
    s.restarts = 0
    const { user_id, room_id, game_id } = message
    s.user = { user_id, room_id, game_id }
    setQueue(message.queue)
    // WS-CONN-1: the same target, then the pending move. What was final stays final.
    const { status } = s.following
    if (status === 'loading' || status === 'live') watch()
    if (s.pending && s.pending.accepted === null && s.due.move_again === undefined) sendMove()
  }

  /** Drops what one person knows, before another one looks at this tab. */
  function forget() {
    s.room = null
    s.game = null
    s.reactions = []
    s.chat = null
    dropMove()
    if (!s.target) s.following = { status: 'none' }
    else s.following = { status: canExist(s.target) ? 'loading' : 'not_found' }
  }

  function tokenChanged(token: string | null) {
    if (token === s.token) return
    s.token = token
    if (s.link.at === 'idle' || s.link.at === 'stopped' || s.link.at === 'outdated') {
      if (token === null) forget()
      return
    }
    // Signed out here or in another tab. With another token the session changed: a guest who
    // registers in mid-game stays in (WS-AUTH-4), and `welcome` tells if it is someone else.
    if (token === null) forget()
    else s.attempt = 0
    connect()
  }

  // --- Following -----------------------------------------------------------

  /** WS-WATCH-1. Joins, reloads, fills a gap and comes back, all the same way. */
  function watch() {
    delete s.due.watch_again
    if (!isOpen()) return
    const target = s.target && canExist(s.target) ? s.target : null
    send({ type: 'watch', target })
    if (!target) return // It has no answer.
    s.watches = [...s.watches, target]
    s.due.watch_answer = now + ANSWER
  }

  /** WS-SEQ-1: `watch` once, however many messages come before the snapshot. */
  function fillGap() {
    if (s.watches.length === 0 && s.due.watch_again === undefined) watch()
  }

  function follow(target: WatchTarget | null) {
    if (sameTarget(target, s.target)) return
    s.target = target
    forget()
    if (isOpen()) watch()
    else if (target && (s.link.at === 'idle' || s.link.at === 'stopped')) connect()
  }

  /** Answers come in the order of the requests, so this one also covers the older ones. */
  function watchAnswered(target: WatchTarget) {
    const index = s.watches.findIndex(watched => sameTarget(watched, target))
    s.watches = s.watches.slice(index + 1)
    if (s.watches.length === 0) delete s.due.watch_answer
    s.attempt = 0 // WS-CONN-1
  }

  /** WS-WATCH-5 */
  function watchFailed(code: ServerError['code']) {
    const failed = s.watches[0]
    s.watches = s.watches.slice(1)
    if (s.watches.length > 0) return // About an older target.
    delete s.due.watch_answer
    if (code === 'rate_limited' || code === 'server_error') s.due.watch_again = now + WATCH_AGAIN
    // Without a `watch` it is about the game on screen: a spectator may not see it any more.
    else if (failed || s.following.status === 'live') s.following = { status: 'not_found' }
  }

  const isTarget = (target: WatchTarget) => sameTarget(target, s.target)

  // --- Room ----------------------------------------------------------------

  /**
   * WS-ROOM-2: only a lower version is old. The server sends the same version again when just
   * `connected` changed, so for equal ones the socket's message wins over an HTTP answer.
   */
  function showRoom(room: Room, from: 'socket' | 'http') {
    const known = s.room?.version ?? -1
    if (room.version > known || (room.version === known && from === 'socket')) s.room = room
    s.following = { status: 'live' }
  }

  function roomAnswer(room: Room) {
    if (!isTarget({ type: 'room', room_id: room.room_id })) return
    // The answer to leaving is not news about a room they follow (WS-ROOM-1).
    const isMember = room.seats.some(
      ({ occupant }) => occupant.type === 'person' && occupant.player.user_id === s.user?.user_id
    )
    if (!isMember) return
    if (s.following.status === 'room_ended') watch() // They joined again.
    showRoom(room, 'http')
  }

  function setQueue(status: QueueStatus) {
    // WS-QUEUE-1: a tab that does not show the queue only learns that there is a game.
    if (status.type === 'matched' && s.user) s.user = { ...s.user, game_id: status.game_id }
    const ignored = status.type === 'matched' && !s.showsQueue
    s.queue = { status: ignored ? { type: 'idle' } : status, at: now }
  }

  // --- Game ----------------------------------------------------------------

  /** WS-WATCH-4: a snapshot always replaces the screen. */
  function snapshot(message: ServerSeatSnapshot | ServerSpectatorSnapshot) {
    const { game_id, seq, ranked, view, clocks, players, recent, outcome } = message
    const from = recent[0]?.seq ?? seq + 1
    s.game = {
      game_id,
      seq,
      ranked,
      view,
      clocks,
      arrivedAt: now,
      players,
      log: [...(s.game?.log.filter(move => move.seq < from) ?? []), ...recent].slice(-LOG_LENGTH),
      outcome,
      delay_ms: message.type === 'spectator_snapshot' ? message.delay_ms : 0,
    }
    s.following = { status: 'live' }
    settleMove()
  }

  /** WS-SEQ-1 */
  function update({ seq, origin, events, view, clocks }: ServerSeatUpdate | ServerSpectatorUpdate) {
    if (!s.game || s.watches.length > 0 || seq <= s.game.seq) return
    if (seq > s.game.seq + 1) return fillGap()
    s.game = {
      ...s.game,
      seq,
      view,
      clocks,
      arrivedAt: now,
      log: [...s.game.log, { seq, origin, events }].slice(-LOG_LENGTH),
    }
    settleMove()
  }

  /** WS-SEQ-2 */
  function status({ seq, clocks, players }: ServerMessage & { type: 'game_status' }) {
    if (!s.game || s.watches.length > 0) return
    if (seq > s.game.seq) return fillGap()
    s.game = { ...s.game, players }
    if (seq === s.game.seq) s.game = { ...s.game, clocks, arrivedAt: now }
    // WS-WATCH-2: after this the socket follows nothing, so do not ask for it again.
    const { view } = s.game
    const own = view.type === 'seat' && players.find(player => player.seat === view.seat)
    if (own && own.type === 'person' && own.control.type === 'bot') {
      if (own.control.reason === 'left') s.following = { status: 'left' }
    }
  }

  // --- Moves ---------------------------------------------------------------

  function sendMove() {
    delete s.due.move_again
    if (!s.pending || !isOpen()) return // `welcome` sends it.
    send(s.pending.message)
    s.due.move_answer = now + ANSWER
  }

  function dropMove() {
    s.pending = null
    delete s.due.move_answer
    delete s.due.move_again
    delete s.due.move_shown
  }

  function fail(move: Move | null, why: Failure['why']) {
    s.count += 1
    s.failure = { id: s.count, move, why }
  }

  /** WS-MOVE-3: it ends once it is both accepted and on screen, in either order. */
  function settleMove() {
    const accepted = s.pending?.accepted
    if (accepted != null && s.game && s.game.seq >= accepted) dropMove()
  }

  /** WS-MOVE-3: the answer to another move is ignored. */
  const isPending = (id: Uuid) => s.pending?.message.client_move_id === id

  function moveRejected(rejection: Rejection) {
    if (!s.pending) return
    const { message, failures } = s.pending
    const reason = rejection.type === 'server' ? rejection.reason : null
    if (reason !== 'rate_limited' && reason !== 'server_error') {
      // Final, also when this build does not know the reason (WS-VER-3).
      dropMove()
      fail(message.move, rejection)
      return
    }
    // WS-MOVE-8
    delete s.due.move_answer
    if (failures < MOVE_AGAIN.length) {
      s.pending = { ...s.pending, failures: failures + 1 }
      s.due.move_again = now + MOVE_AGAIN[failures]
      return
    }
    dropMove()
    fail(message.move, { type: 'gave_up' })
    fillGap()
  }

  // --- Messages ------------------------------------------------------------

  function receive(message: ServerMessage) {
    if (message.type === 'closing') return closing(message)
    if (message.type === 'welcome') welcome(message)
    if (!isOpen()) return
    s.due.silence = now + SILENCE // WS-CONN-2: anything that arrives will do.
    delete s.due.pong

    switch (message.type) {
      case 'room': {
        const target: WatchTarget = { type: 'room', room_id: message.room.room_id }
        watchAnswered(target)
        if (isTarget(target)) showRoom(message.room, 'socket')
        return
      }
      case 'room_ended':
        if (!isTarget({ type: 'room', room_id: message.room_id })) return
        s.following = { status: 'room_ended', reason: message.reason }
        return
      case 'chat': // WS-TALK-2: a waiting room and its game have one id.
        s.count += 1
        s.chat = { id: s.count, said: message }
        return
      case 'queue':
        return setQueue(message.status)
      case 'friend_request':
      case 'friend_added':
      case 'room_invitation':
      case 'room_invitation_ended':
        s.count += 1
        s.news = { id: s.count, message }
        return
      case 'seat_snapshot':
      case 'spectator_snapshot': {
        const target: WatchTarget = { type: 'game', game_id: message.game_id }
        watchAnswered(target)
        if (isTarget(target)) snapshot(message)
        return
      }
      case 'error':
        if (message.about === 'watch') watchFailed(message.code)
        else if (message.about === 'move' && s.pending) {
          const { move } = s.pending.message
          dropMove() // WS-MOVE-7
          fail(move, { type: 'request', code: message.code })
        } else if (message.about === 'resume_play') {
          fail(null, { type: 'request', code: message.code })
        }
        return
      case 'move_accepted':
        if (!s.pending || !isPending(message.client_move_id)) return
        s.pending = { ...s.pending, accepted: message.seq }
        delete s.due.move_answer
        s.due.move_shown = now + ANSWER
        settleMove()
        return
      case 'move_rejected':
        if (isPending(message.client_move_id)) moveRejected(message.rejection)
        return
    }

    // The rest is about one game. WS-WATCH-1: only the last target counts.
    if (message.type === 'welcome' || !('game_id' in message)) return
    if (!isTarget({ type: 'game', game_id: message.game_id })) return
    switch (message.type) {
      case 'seat_update':
      case 'spectator_update':
        return update(message)
      case 'game_status':
        return status(message)
      case 'game_over': // WS-END-1: again when there is a rematch.
        if (s.game) s.game = { ...s.game, outcome: message.outcome }
        return
      case 'reaction':
        s.count += 1
        s.reactions = [
          ...s.reactions,
          { id: s.count, seat: message.seat, reaction: message.reaction, at: now },
        ].slice(-REACTIONS_KEPT)
    }
  }

  // --- Time ----------------------------------------------------------------

  /** WS-CONN-2 */
  function checkAlive() {
    if (!isOpen() || s.due.pong !== undefined) return
    send({ type: 'ping' })
    s.due.pong = now + PONG
    delete s.due.silence
  }

  function tick() {
    const came = (timer: Timer) => {
      const time = s.due[timer]
      if (time === undefined || time > now) return false
      delete s.due[timer]
      return true
    }
    if (came('connect')) connect()
    // No handshake, no pong, or no answer to a `watch` or a `move`: the line is dead (WS-CONN-2).
    else if (['opening', 'pong', 'watch_answer', 'move_answer'].some(t => came(t as Timer))) {
      reconnect()
    }
    if (came('silence')) checkAlive()
    if (came('watch_again')) watch()
    if (came('move_again')) sendMove()
    if (came('move_shown')) fillGap()
  }

  // --- The app -------------------------------------------------------------

  function tryAgain() {
    if (s.link.at === 'outdated') {
      effects.push({ do: 'reload', asked: true })
    } else if (s.link.at === 'stopped') {
      s.attempt = 0
      if (s.target) s.following = { status: 'loading' }
      connect()
    } else if (s.following.status === 'not_found' || s.following.status === 'room_ended') {
      if (!s.target || !canExist(s.target)) return
      s.following = { status: 'loading' }
      watch()
    }
  }

  function move(message: Move, client_move_id: Uuid) {
    // One at a time (WS-MOVE-3), and only from a screen that is connected.
    if (s.pending || !isOpen() || s.game?.view.type !== 'seat') return
    const { game_id, seq } = s.game
    s.pending = {
      message: { type: 'move', game_id, expected_seq: seq, client_move_id, move: message },
      failures: 0,
      accepted: null,
    }
    sendMove()
  }

  switch (input.type) {
    case 'follow':
      follow(input.target)
      break
    case 'show_queue':
      s.showsQueue = input.shown
      if (s.queue.status.type === 'matched') s.queue = { status: { type: 'idle' }, at: now }
      if (input.shown && s.link.at === 'idle') connect()
      break
    case 'want_news':
      s.wantsNews = input.wanted
      if (input.wanted && s.link.at === 'idle') connect()
      break
    case 'move':
      move(input.move, input.client_move_id)
      break
    case 'resume_play': // WS-AWAY-3: only because the person asked.
      if (isOpen() && s.game) send({ type: 'resume_play', game_id: s.game.game_id })
      break
    case 'react':
      if (isOpen() && s.game) {
        send({ type: 'react', game_id: s.game.game_id, reaction: input.reaction })
      }
      break
    case 'try_again':
      tryAgain()
      break
    case 'room_answer':
      roomAnswer(input.room)
      break
    case 'token':
      tokenChanged(input.token)
      break
    case 'opened':
      if (s.link.at !== 'connecting') break
      send({ type: 'hello', protocol: PROTOCOL, token: s.link.token }) // WS-AUTH-2
      s.link = { at: 'greeting', token: s.link.token }
      break
    case 'message':
      receive(input.message)
      break
    case 'closed': // WS-CLOSE-1: without `closing`, connect again. Too big a message would be again.
      if (!['connecting', 'greeting', 'open'].includes(s.link.at)) break
      if (input.code === TOO_BIG) stop('message_too_large')
      else reconnect()
      break
    case 'tick':
      tick()
      break
    case 'wake':
      tick()
      checkAlive()
      break
    case 'connect_now':
      connectNow()
      break
    case 'sign_in_settled': // WS-AUTH-4
      if (s.link.at !== 'signing_in') break
      if (s.token && s.token !== s.link.token) reconnect()
      else {
        effects.push({ do: 'forget_token', token: s.link.token })
        s.link = { at: 'signed_out' }
      }
      break
  }
  return { state: s, effects }
}
