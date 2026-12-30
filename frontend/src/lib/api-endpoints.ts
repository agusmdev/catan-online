export const API = {
  AUTH: {
    LOGIN: '/auth/login',
    LOGOUT: '/auth/logout',
    /** Ends every session of the user but this one. */
    LOGOUT_OTHERS: '/auth/logout/others',
    GUEST: '/auth/guest',
    /** Whether this server sends emails, such as the links below. */
    EMAILS: '/auth/emails',
    PASSWORD_RESET: '/auth/password/reset',
    PASSWORD_CONFIRM: '/auth/password/confirm',
    /** Sends the link again to the signed-in player's address. */
    EMAIL_VERIFY: '/auth/email/verify',
    EMAIL_CONFIRM: '/auth/email/verify/confirm',
    /** Which providers, such as Google, this server can sign people in with. */
    OAUTH_PROVIDERS: '/auth/oauth/providers',
    /** The target of a form, not of a request: it sends the browser to the provider. */
    OAUTH_START: (provider: 'google') => `/auth/oauth/${provider}/start`,
  },
  USERS: {
    ME: '/users/me',
    EMAIL: '/users/me/email', // PUT
    PASSWORD: '/users/me/password', // PUT
    /** What everybody may know about a person. */
    PROFILE: (id: string) => `/users/${id}`,
    /** The finished games of a person: all of their own, and of others the ones the reader may see. */
    MATCHES: (id: string) => `/users/${id}/games`,
  },
  RATINGS: {
    LEADERBOARD: '/ratings',
    DETAIL: (id: string) => `/ratings/${id}`,
    PLACE: (id: string) => `/ratings/${id}/place`,
    CHANGES: (id: string) => `/ratings/${id}/changes`,
  },
  GAMES: {
    LIST: '/games',
    /** For good: a bot plays on. */
    LEAVE: (id: string) => `/games/${id}/leave`,
    /** What the players write to each other. */
    CHAT: (id: string) => `/games/${id}/chat`, // GET, POST
    /** The numbers of a finished game, the same for every reader. */
    STATISTICS: (id: string) => `/games/${id}/statistics`,
    /** A finished game again, move by move. */
    REPLAY: (id: string) => `/games/${id}/replay`,
  },
  BLOCKS: {
    LIST: '/blocks',
    PERSON: (id: string) => `/blocks/${id}`, // PUT, DELETE
  },
  REPORTS: '/reports',
  /** The search for a ranked game: POST to join, DELETE to leave. */
  QUEUE: '/queue',
  ROOMS: {
    CREATE: '/rooms',
    /** The rooms that everybody finds. */
    LIST_PUBLIC: '/rooms/public',
    JOIN: '/rooms/join',
    /** Who invites with a code, and who is inside. */
    PREVIEW: '/rooms/preview',
    /** Watch the game of a code, without a seat. */
    WATCH: '/rooms/watch',
    /** Whether the room is in that list. */
    PUBLIC: (id: string) => `/rooms/${id}/public`, // PUT
    SPECTATORS: (id: string) => `/rooms/${id}/spectators`, // GET, PUT
    SPECTATOR: (id: string, userId: string) => `/rooms/${id}/spectators/${userId}`, // DELETE
    DETAIL: (id: string) => `/rooms/${id}`, // GET, and DELETE to close it
    LEAVE: (id: string) => `/rooms/${id}/leave`,
    SEAT: (id: string) => `/rooms/${id}/seat`,
    COLOUR: (id: string) => `/rooms/${id}/colour`,
    READY: (id: string) => `/rooms/${id}/ready`,
    SETTINGS: (id: string) => `/rooms/${id}/settings`,
    HOST: (id: string) => `/rooms/${id}/host`,
    BOT: (id: string, seat: number) => `/rooms/${id}/seats/${seat}/bot`, // PUT, DELETE
    PLAYER: (id: string, userId: string) => `/rooms/${id}/players/${userId}`, // DELETE
    /** The people a host took out. */
    REMOVED: (id: string) => `/rooms/${id}/removed`,
    LET_BACK: (id: string, userId: string) => `/rooms/${id}/removed/${userId}`, // DELETE
    START: (id: string) => `/rooms/${id}/start`,
    /** Of an ended game: its id is the one of its room. */
    REMATCH: (id: string) => `/rooms/${id}/rematch`,
  },
  /** For accounts only. A request is named by the other person. */
  FRIENDS: {
    LIST: '/friends',
    FRIEND: (userId: string) => `/friends/${userId}`, // DELETE
    CODE: '/friends/code', // GET, and POST for a new one
    REQUESTS: '/friends/requests',
    REQUEST: (userId: string) => `/friends/requests/${userId}`, // DELETE to take it back
    ACCEPT: (userId: string) => `/friends/requests/${userId}/accept`,
    DECLINE: (userId: string) => `/friends/requests/${userId}/decline`,
    INVITATIONS: '/friends/invitations',
    ACCEPT_INVITATION: (id: string) => `/friends/invitations/${id}/accept`,
    DECLINE_INVITATION: (id: string) => `/friends/invitations/${id}/decline`,
  },
  /** The WebSocket of rooms and games: lib/socket/client.ts. */
  SOCKET: '/ws',
} as const

/**
 * The player's games: `open` are the ones to go back to, so none that they left for good. `started`
 * are all that they may report somebody for, and some rooms that closed before their game.
 */
export type GamesList = 'open' | 'recent' | 'started'

const GAMES_QUERY: Record<GamesList, Record<string, string>> = {
  open: { status__in: 'running,lobby', left: 'false', size: '20' },
  recent: { status__in: 'finished,aborted', order_by: '-finished_at', size: '5' },
  started: { status__in: 'running,finished,aborted', order_by: '-created_at', size: '100' },
}

export const buildGamesListUrl = (list: GamesList) =>
  `${API.GAMES.LIST}?${new URLSearchParams(GAMES_QUERY[list])}`

/** One page of a list, in the order the server gives it. */
export const buildPageUrl = (path: string, page: number, size: number) =>
  `${path}?${new URLSearchParams({ page: String(page), size: String(size) })}`

export const buildPublicRoomsUrl = (started: boolean, size: number) =>
  `${API.ROOMS.LIST_PUBLIC}?${new URLSearchParams({ started: String(started), size: String(size) })}`

/** The most steps that one answer of the replay may have. */
const REPLAY_PAGE = '100'

export const buildReplayUrl = (gameId: string, fromSeq: number) =>
  `${API.GAMES.REPLAY(gameId)}?${new URLSearchParams({ from_seq: String(fromSeq), limit: REPLAY_PAGE })}`

/** The backend's largest page. */
const PAGE = '100'

export const buildFriendsListUrl = (page: number) =>
  `${API.FRIENDS.LIST}?${new URLSearchParams({ size: PAGE, page: String(page) })}`

/** The newest messages. */
export const buildChatUrl = (gameId: string) => buildPageUrl(API.GAMES.CHAT(gameId), 1, 100)

/** Who sent the request or the invitation: the others, or the player. */
export type Direction = 'received' | 'sent'

export const buildFriendRequestsUrl = (direction: Direction) =>
  `${API.FRIENDS.REQUESTS}?${new URLSearchParams({ size: PAGE, direction })}`

export const buildInvitationsUrl = (direction: Direction) =>
  `${API.FRIENDS.INVITATIONS}?${new URLSearchParams({ size: PAGE, direction })}`

/**
 * Makes `%`, `_` and `\` match themselves in an ILIKE pattern (backslash is Postgres' default escape).
 * For list URL builders with a text filter: `name__ilike=%${escapeLikePattern(name)}%`.
 */
export function escapeLikePattern(text: string): string {
  return text.replace(/[\\%_]/g, '\\$&')
}
