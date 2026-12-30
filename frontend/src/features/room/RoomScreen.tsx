import { useEffect, useRef } from 'react'
import { Link, useNavigate } from '@tanstack/react-router'
import { DoorOpenIcon } from 'lucide-react'
import { toast } from 'sonner'
import { ConnectNow } from '@/components/ConnectNow'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { Page } from '@/components/Page'
import { Button, buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { GuestUpgrade } from '@/features/friends/GuestUpgrade'
import { InviteFriends } from '@/features/friends/InviteFriends'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useIsTall, useIsWide } from '@/hooks/useSize'
import { useExitRoom, useRoomControls } from '@/hooks/useRooms'
import { t } from '@/i18n/es'
import { getErrorMessage } from '@/lib/error-handler'
import { tryAgain, useRoom, type Connection } from '@/lib/socket/hooks'
import type { Room, Uuid } from '@/lib/socket/messages'
import { cn } from '@/lib/utils'
import { ColourPicker } from './ColourPicker'
import { DeadEnd } from './DeadEnd'
import { Invite } from './Invite'
import { colourChoices, hostName, peopleOf, seatOf, type PersonSeat } from './seats'
import { RoomChat } from './RoomChat'
import { RemovedPeople } from './RemovedPeople'
import { SeatRow } from './SeatRow'
import { Settings } from './Settings'
import { StartBar } from './StartBar'

const text = t.room

/** From the invitation to the first roll: everything a group settles before the game. */
export function RoomScreen({ roomId }: { roomId: Uuid }) {
  const { room, connection, following } = useRoom(roomId)
  const { data: user, error, retry } = useCurrentUser()

  useOpenGame(room)

  if (connection === 'replaced' || connection === 'stopped' || connection === 'outdated') {
    const why = t.connection[connection]
    return (
      <DeadEnd title={why.title} text={why.description}>
        <Button onClick={tryAgain}>{why.action}</Button>
      </DeadEnd>
    )
  }
  if (following.status === 'room_ended') return <Ended why={following.reason} code={room?.code} />
  if (following.status === 'not_found') {
    // With a room, they were in it and lost it while this page was not connected.
    return <Ended why={room ? 'gone' : 'notFound'} code={room?.code} />
  }
  if (!user && error) return <LoadFailed error={error} onRetry={() => void retry()} />
  if (!room || !user) return <Loading connection={connection} />
  if (room.game_id) return <Opening />
  const me = seatOf(room, user.id)
  return me ? (
    <Lobby
      room={room}
      me={me}
      connection={connection}
      chat={<RoomChat room={room} me={user.id} />}
    />
  ) : (
    <Ended why="gone" code={room.code} />
  )
}

/** Everybody goes to the game by themselves, and a room whose game runs leads back into it. */
function useOpenGame(room: Room | null) {
  const navigate = useNavigate()
  const gameId = room?.game_id
  useEffect(() => {
    // `replace`: "back" from the game must not land here and be sent forward again.
    if (gameId) void navigate({ to: '/partida/$gameId', params: { gameId }, replace: true })
  }, [gameId, navigate])
}

/** Chairs behind the table, and on the table everything the group settles before the game. */
export function Lobby({
  room,
  me,
  connection,
  chat,
}: {
  room: Room
  me: PersonSeat
  connection: Connection
  /** None in an example: it has no server. */
  chat?: React.ReactNode
}) {
  const bar = useRef<HTMLDivElement>(null)
  // Large text, or a phone on its side: then the bar would hide the room.
  const isBarTall = useIsTall(bar, 1 / 3)
  const isWide = useIsWide()
  const controls = useRoomControls(room.room_id)
  useHostNews(room, me)
  const isHost = me.occupant.player.user_id === room.host
  const isFull = room.seats.every(({ occupant }) => occupant.type === 'person')
  // The change on its way shows at once.
  const colour = controls.pending?.do === 'colour' ? controls.pending.colour : me.colour

  const invite = (
    <Invite
      key="invite"
      code={room.code}
      isFull={isFull}
      friends={
        me.occupant.player.is_guest ? (
          <GuestUpgrade text={t.friends.guest.room} />
        ) : (
          <InviteFriends
            roomId={room.room_id}
            inside={peopleOf(room).map(({ occupant }) => occupant.player.user_id)}
            isFull={isFull}
          />
        )
      }
    />
  )
  const table = (
    <section key="table" aria-label={text.seats.title} className="min-w-0">
      <ol className="flex flex-wrap justify-center gap-3">
        {room.seats.map(seat => (
          <SeatRow key={seat.seat} room={room} seat={seat} me={me} controls={controls} />
        ))}
      </ol>
      <p className="mt-3 text-sm text-muted-foreground short:hidden">{text.seats.order}</p>
    </section>
  )
  const colours = (
    <Card key="colours" className="p-4 sm:p-5">
      <ColourPicker
        value={colour}
        choices={colourChoices(room, me)}
        onChange={value => controls.change({ do: 'colour', colour: value })}
      />
      {isHost && <RemovedPeople roomId={room.room_id} />}
    </Card>
  )
  const startBar = (
    <div
      key="start"
      ref={bar}
      className={cn(
        'max-lg:-mx-3 max-lg:px-3 max-lg:py-3 sm:max-lg:-mx-4 sm:max-lg:px-4 lg:px-1 short:py-2',
        !isBarTall &&
          'max-lg:surface-table max-lg:oak max-lg:sticky max-lg:bottom-0 max-lg:z-hud max-lg:border-t max-lg:border-line-strong max-lg:pb-[max(0.75rem,env(safe-area-inset-bottom))] max-lg:shadow-float'
      )}
    >
      <StartBar room={room} me={me} controls={controls} />
    </div>
  )
  const rest = (
    <div key="rest" className="space-y-4">
      <Settings room={room} isHost={isHost} controls={controls} />
      <Exit room={room} isHost={isHost} />
    </div>
  )

  return (
    <Page
      scene="wall"
      title={isHost ? text.yourTitle : text.title(hostName(room))}
      lead={<ConnectionNote connection={connection} />}
      standing={isWide || !isHost ? 'md:-mt-[182px] md:pt-0 short:-mt-[98px]' : undefined}
    >
      {/* The order here is the order on screen, so the Tab key follows it too. */}
      {isWide ? (
        <div className="space-y-6">
          {table}
          {startBar}
          <div className="grid grid-cols-2 items-start gap-6">
            <div className="space-y-6">
              {colours}
              {invite}
            </div>
            <div className="space-y-6">
              {chat}
              {rest}
            </div>
          </div>
        </div>
      ) : (
        <div className="flex flex-col gap-4">
          {/* The host invites first. Who comes in wants to see the table. */}
          {isHost && invite}
          {table}
          {isBarTall && startBar}
          {chat}
          {colours}
          {!isHost && invite}
          {rest}
          {!isBarTall && startBar}
        </div>
      )}
    </Page>
  )
}

/** Says it when somebody else becomes the host, for example because the last one left. */
function useHostNews(room: Room, me: PersonSeat) {
  const shown = useRef(room.host)
  useEffect(() => {
    if (shown.current === room.host) return
    shown.current = room.host
    const isMe = room.host === me.occupant.player.user_id
    toast.info(isMe ? text.seats.hostIsYou : text.seats.hostGiven(hostName(room)))
  }, [room, me])
}

function ConnectionNote({ connection }: { connection: Connection }) {
  if (connection !== 'reconnecting' && connection !== 'restarting') return null
  return (
    <div className="my-2 flex flex-wrap items-center gap-x-3 gap-y-2">
      <p role="status" className="text-link">
        {t.connection.note[connection]}
      </p>
      <ConnectNow />
    </div>
  )
}

function Exit({ room, isHost }: { room: Room; isHost: boolean }) {
  const navigate = useNavigate()
  const exit = useExitRoom(room.room_id, () => void navigate({ to: '/home' }))
  const people = room.seats.filter(({ occupant }) => occupant.type === 'person').length
  return (
    <div>
      <div className="flex flex-wrap gap-2">
        <Button
          variant="ghost"
          loading={exit.isPending && exit.variables === 'leave'}
          onClick={() => exit.mutate('leave')}
        >
          <DoorOpenIcon aria-hidden />
          {text.leave.action}
        </Button>
        {isHost && (
          <ConfirmDialog
            trigger={
              <Button variant="ghost" className="text-link">
                {text.close.action}
              </Button>
            }
            title={text.close.title}
            description={text.close.text}
            confirmLabel={text.close.confirm}
            cancelLabel={text.close.cancel}
            isPending={exit.isPending}
            onConfirm={() => exit.mutate('close')}
          />
        )}
      </div>
      {isHost && people > 1 && (
        <p className="px-4 text-sm text-muted-foreground">{text.leave.hostNote}</p>
      )}
    </div>
  )
}

type EndReason = 'left' | 'removed' | 'closed' | 'gone' | 'notFound'

function Ended({ why, code }: { why: EndReason; code?: string }) {
  const end = text.end[why]
  const canReturn = code && why !== 'closed' && why !== 'removed'
  return (
    <DeadEnd title={end.title} text={end.text}>
      {canReturn && (
        <Link to="/home" className={buttonVariants({ variant: 'ghost' })}>
          {text.end.home}
        </Link>
      )}
      {canReturn ? (
        <Link to="/unirse/$code" params={{ code }} className={buttonVariants()}>
          {text.end.back}
        </Link>
      ) : (
        <Link to="/home" className={buttonVariants()}>
          {why === 'notFound' ? text.end.enterCode : text.end.create}
        </Link>
      )}
    </DeadEnd>
  )
}

function LoadFailed({ error, onRetry }: { error: Error; onRetry: () => void }) {
  return (
    <DeadEnd title={text.end.failed.title} text={getErrorMessage(error)}>
      <Link to="/home" className={buttonVariants({ variant: 'ghost' })}>
        {text.end.home}
      </Link>
      <Button onClick={onRetry}>{text.end.retry}</Button>
    </DeadEnd>
  )
}

function Opening() {
  return (
    <p role="status" className="px-4 pt-40 text-center font-display text-2xl">
      {text.begin.opening}
    </p>
  )
}

function Loading({ connection }: { connection: Connection }) {
  return (
    <Page
      aria-busy
      scene="wall"
      title={<span className="sr-only">{text.loading}</span>}
      lead={<ConnectionNote connection={connection} />}
    >
      <Skeleton className="h-72" />
    </Page>
  )
}
