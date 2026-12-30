import { useState } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { HomePage } from '@/features/home/HomePage'
import { LandingPage } from '@/features/home/LandingPage'
import { Lobby } from '@/features/room/RoomScreen'
import { seatOf } from '@/features/room/seats'
import { queryKeys } from '@/lib/query-keys'
import type { Room } from '@/lib/socket/messages'
import { friendRoom, openGames, ownRoom, recentGames, user } from './sample-pages'

const nothing = () => undefined
const lobby = (room: Room) => <Lobby room={room} me={seatOf(room, user.id)!} connection="online" />

/** Pages with sample data, for the eye alone: what is pressed there reaches no server. */
const PAGES = {
  inicio: () => <LandingPage />,
  casa: () => <HomePage user={user} onWelcomed={nothing} />,
  nuevo: () => <HomePage user={{ ...user, is_guest: true }} isNew onWelcomed={nothing} />,
  sala: () => lobby(ownRoom),
  invitado: () => lobby(friendRoom),
}
export type PageSample = keyof typeof PAGES
export const PAGE_SAMPLES = Object.keys(PAGES) as [PageSample, ...PageSample[]]

export function PageSamples({ page }: { page: PageSample }) {
  const [client] = useState(() => {
    const filled = new QueryClient({
      defaultOptions: { queries: { staleTime: Infinity, enabled: false } },
    })
    filled.setQueryData(queryKeys.users.me(), user)
    filled.setQueryData(queryKeys.games.list('open'), openGames)
    filled.setQueryData(queryKeys.games.list('recent'), recentGames)
    return filled
  })
  return <QueryClientProvider client={client}>{PAGES[page]()}</QueryClientProvider>
}
