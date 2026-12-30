import { useEffect, useState } from 'react'
import { useChat } from '@/hooks/useChat'
import type { Uuid } from '@/lib/socket/messages'

/** The last message that this tab showed, so that a reload does not make all of them new. */
const NOTE = 'comarca.chat-seen'

function readSeen(gameId: string | null): number {
  if (!gameId) return 0
  try {
    const note = JSON.parse(sessionStorage.getItem(NOTE) ?? 'null') as {
      game: string
      at: number
    } | null
    return note?.game === gameId ? note.at : 0
  } catch {
    return 0
  }
}

/** What was read in the waiting room is not new in its game. */
export function markSeen(gameId: string, at: number) {
  try {
    sessionStorage.setItem(NOTE, JSON.stringify({ game: gameId, at }))
  } catch {
    // Then they are new again.
  }
}

/** The chat of the game on screen. It stays open whatever happens in the game. */
export function useGameChat(gameId: string | null, me: Uuid | null) {
  const { data: messages, isError, refetch } = useChat(gameId)
  const [isOpen, setIsOpen] = useState(false)
  const [seen, setSeen] = useState(() => readSeen(gameId))

  const newest = messages?.at(-1)?.sent_at ?? 0
  if (isOpen && newest > seen) setSeen(newest)
  useEffect(() => {
    if (gameId && seen > 0) markSeen(gameId, seen)
  }, [gameId, seen])

  const unread = isOpen
    ? 0
    : (messages?.filter(message => message.player.user_id !== me && message.sent_at > seen)
        .length ?? 0)
  return { messages, failed: isError && !messages, refetch, isOpen, setIsOpen, unread }
}

export type GameChat = ReturnType<typeof useGameChat>
