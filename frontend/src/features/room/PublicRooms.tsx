import { useState } from 'react'
import { Link } from '@tanstack/react-router'
import { LoadError } from '@/components/LoadError'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { usePublicRooms } from '@/hooks/useRooms'
import { t } from '@/i18n/es'
import type { PublicRoom } from '@/types/room'

const text = t.room.public.list
const FEW = 5
/** The backend's largest page. */
const MANY = 100

/** The rooms that anybody may enter: first those with a free place, then the games to watch. */
export function PublicRooms() {
  const [size, setSize] = useState(FEW)
  const toJoin = usePublicRooms(false, size)
  const toWatch = usePublicRooms(true, size)
  const error = toJoin.error ?? toWatch.error
  const isEmpty = toJoin.data?.total === 0 && toWatch.data?.total === 0
  const hasMore = [toJoin.data, toWatch.data].some(rooms => rooms && rooms.total > size)

  return (
    <Card className="p-4 sm:p-6">
      <h2 className="text-2xl">{text.title}</h2>
      {toJoin.data && toWatch.data ? (
        <>
          {isEmpty && <p className="mt-1 text-muted-foreground">{text.empty}</p>}
          <Rooms title={text.toJoin} rooms={toJoin.data.items} />
          <Rooms title={text.toWatch} rooms={toWatch.data.items} started />
          {hasMore && size < MANY && (
            <Button variant="link" className="px-0" onClick={() => setSize(MANY)}>
              {text.more}
            </Button>
          )}
        </>
      ) : error ? (
        <LoadError
          title={text.loadFailed}
          error={error}
          onRetry={() => void Promise.all([toJoin.refetch(), toWatch.refetch()])}
        />
      ) : (
        <div aria-busy className="mt-3">
          <p className="sr-only">{text.loading}</p>
          <Skeleton className="h-14" />
        </div>
      )}
    </Card>
  )
}

interface RoomsProps {
  title: string
  rooms: PublicRoom[]
  /** Their games began, so one can only watch them. */
  started?: boolean
}

function Rooms({ title, rooms, started = false }: RoomsProps) {
  if (rooms.length === 0) return null
  return (
    <section aria-label={title} className="mt-4">
      <h3 className="text-lg font-bold">{title}</h3>
      <ul className="divide-y divide-line">
        {rooms.map(room => (
          <RoomRow key={room.code} room={room} started={started} />
        ))}
      </ul>
    </section>
  )
}

function RoomRow({ room, started }: { room: PublicRoom; started: boolean }) {
  const people = [room.host, ...room.others]
  const { settings } = t.room
  return (
    <li className="relative flex min-h-touch flex-wrap items-center gap-x-3 py-3">
      <div className="flex shrink-0 -space-x-4 max-sm:hidden">
        {people.map((person, index) => (
          <PlayerAvatar key={index} name={person.display_name} avatar={person.avatar} />
        ))}
      </div>
      <div className="min-w-0 flex-1 basis-40">
        <p className="truncate font-bold">
          {/* The whole row is the way in. */}
          <Link
            to={started ? '/mirar/$code' : '/unirse/$code'}
            params={{ code: room.code }}
            className="underline decoration-1 underline-offset-4 outline-none after:absolute after:inset-0 after:rounded-md hover:after:bg-wash focus-visible:after:outline-3 focus-visible:after:outline-ring"
          >
            {t.room.title(room.host.display_name)}
          </Link>
        </p>
        <p className="text-sm text-muted-foreground">
          {[
            started
              ? text.playing(people.length, room.bots)
              : text.free(room.players - people.length, room.players),
            text.board[room.board],
            room.turn_seconds === null
              ? text.noTime
              : text.time(settings.time.value(room.turn_seconds)),
          ].join(' · ')}
        </p>
      </div>
    </li>
  )
}
