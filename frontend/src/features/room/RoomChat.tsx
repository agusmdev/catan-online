import { useEffect, useId, useRef } from 'react'
import { Card } from '@/components/ui/card'
import { ChatForm, useDraft } from '@/features/game/chat/ChatForm'
import { Messages, type AuthorOf } from '@/features/game/chat/Messages'
import { markSeen } from '@/features/game/chat/useGameChat'
import { useChat } from '@/hooks/useChat'
import { t } from '@/i18n/es'
import type { Room, Uuid } from '@/lib/socket/messages'
import { nameIn, seatOf } from './seats'

const text = t.chat

/** The chat of the waiting room. It goes on in the game, which has the same id. */
export function RoomChat({ room, me }: { room: Room; me: Uuid }) {
  const title = useId()
  const { data: messages, isError, refetch } = useChat(room.room_id, room)
  const draft = useDraft()
  const input = useRef<HTMLInputElement>(null)
  const newest = messages?.at(-1)?.sent_at
  useEffect(() => {
    if (newest) markSeen(room.room_id, newest)
  }, [room.room_id, newest])

  const authorOf: AuthorOf = userId => {
    const seat = seatOf(room, userId)
    return seat ? { name: nameIn(room, seat), colour: seat.colour } : null
  }
  return (
    <Card role="region" aria-labelledby={title} className="p-4 sm:p-5">
      <h2 id={title} className="text-2xl">
        {text.title}
      </h2>
      {/* Nothing else in a room speaks of what others write. */}
      <div aria-live="polite" className={messages?.length ? 'my-3 h-56' : 'my-3'}>
        <Messages
          {...{ messages, refetch, authorOf, me }}
          failed={isError && !messages}
          empty={text.emptyRoom}
        />
      </div>
      {/* On a phone the bar with the start lies over the lower edge: the field stops above it. */}
      <div className="max-lg:[&_input]:scroll-mb-36">
        <ChatForm {...draft} gameId={room.room_id} input={input} />
      </div>
    </Card>
  )
}
