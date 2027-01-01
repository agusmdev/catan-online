import { Button } from '@/components/ui/button'
import type { RoomControls } from '@/hooks/useRooms'
import { t } from '@/i18n/es'
import type { Room } from '@/lib/socket/messages'
import { hostName, missingIn, type PersonSeat } from './seats'

const text = t.room

interface StartBarProps {
  room: Room
  me: PersonSeat
  controls: RoomControls
}

/** The one main action, and in words what the game still waits for. */
export function StartBar({ room, me, controls }: StartBarProps) {
  const isHost = me.occupant.player.user_id === room.host
  const missing = missingIn(room)
  const isBusy = (action: 'ready' | 'start') => controls.pending?.do === action
  const { ready } = me.occupant

  return (
    <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between sm:gap-6">
      <div role="status" className="min-w-0 leading-snug">
        {isHost ? <HostNews room={room} missing={missing} /> : <GuestNews room={room} me={me} />}
      </div>
      {isHost ? (
        <Button
          size="lg"
          className="shrink-0"
          // Other settings ask everybody again whether they are ready.
          disabled={missing.length > 0 || controls.isSaving}
          loading={isBusy('start')}
          onClick={() => controls.change({ do: 'start' })}
        >
          {text.begin.action}
        </Button>
      ) : (
        <Button
          size="lg"
          variant={ready ? 'secondary' : 'default'}
          className="shrink-0"
          loading={isBusy('ready')}
          onClick={() => controls.change({ do: 'ready', ready: !ready })}
        >
          {ready ? text.ready.undo : text.ready.action}
        </Button>
      )}
    </div>
  )
}

function HostNews({ room, missing }: { room: Room; missing: string[] }) {
  if (missing.length === 0) {
    const bots = room.seats.filter(({ occupant }) => occupant.type === 'bot').length
    return <p>{bots ? text.begin.readyWithBots(bots) : text.begin.ready}</p>
  }
  const hasEmpty = room.seats.some(({ occupant }) => occupant.type === 'empty')
  return (
    <>
      {missing.map(item => (
        <p key={item} className="font-bold">
          {item}
        </p>
      ))}
      {hasEmpty && (
        <p className="text-sm text-muted-foreground">
          {room.settings.bots ? text.begin.inviteOrBot : text.begin.invite}
        </p>
      )}
    </>
  )
}

function GuestNews({ room, me }: { room: Room; me: PersonSeat }) {
  if (!me.occupant.ready) return <p>{text.ready.ask}</p>
  const missing = missingIn(room)
  if (missing.length === 0) return <p>{text.ready.waitingHost(hostName(room))}</p>
  return <p>{text.ready.waiting(missing.join(' '))}</p>
}
