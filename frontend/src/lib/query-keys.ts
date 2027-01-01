export const queryKeys = {
  users: {
    all: ['users'] as const,
    me: () => ['users', 'me'] as const,
    profile: (userId: string) => ['users', 'profile', userId] as const,
  },
  signInProviders: ['sign-in-providers'] as const,
  emails: ['emails'] as const,
  rooms: {
    all: ['rooms'] as const,
    public: (started: boolean, size: number) => ['rooms', 'public', started, size] as const,
    preview: (code: string) => ['rooms', 'preview', code] as const,
    watch: (code: string) => ['rooms', 'watch', code] as const,
    spectators: (roomId: string, version: number) =>
      ['rooms', 'spectators', roomId, version] as const,
    removed: (roomId: string) => ['rooms', 'removed', roomId] as const,
    change: (roomId: string) => ['rooms', 'change', roomId] as const,
  },
  friends: {
    all: ['friends'] as const,
    list: () => ['friends', 'list'] as const,
    code: () => ['friends', 'code'] as const,
    requests: (direction?: string) =>
      direction
        ? (['friends', 'requests', direction] as const)
        : (['friends', 'requests'] as const),
    invitations: (direction?: string) =>
      direction
        ? (['friends', 'invitations', direction] as const)
        : (['friends', 'invitations'] as const),
  },
  games: {
    all: ['games'] as const,
    list: (list: string) => ['games', 'list', list] as const,
    statistics: (gameId: string) => ['games', 'statistics', gameId] as const,
    replay: (gameId: string) => ['games', 'replay', gameId] as const,
  },
  chat: {
    all: ['chat'] as const,
    game: (gameId: string) => ['chat', gameId] as const,
  },
  blocks: {
    all: ['blocks'] as const,
    list: () => ['blocks', 'list'] as const,
  },
  ranking: {
    all: ['ranking'] as const,
    leaderboard: () => ['ranking', 'leaderboard'] as const,
    standing: (userId: string) => ['ranking', 'standing', userId] as const,
    matches: (userId: string) => ['ranking', 'matches', userId] as const,
  },
}
