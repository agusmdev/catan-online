import { useState } from 'react'
import {
  ArrowDownIcon,
  CheckIcon,
  CrownIcon,
  EllipsisVerticalIcon,
  PlusIcon,
  UserXIcon,
  XIcon,
} from 'lucide-react'
import { Crest } from '@/components/Crest'
import { PaintedIcon } from '@/components/PaintedPicture'
import { FRAME, PlayerAvatar } from '@/components/PlayerAvatar'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Popover } from '@/components/ui/popover'
import { AddPerson } from '@/features/friends/AddPerson'
import { t } from '@/i18n/es'
import type { Room, RoomSeat } from '@/lib/socket/messages'
import type { Avatar } from '@/types/user'
import { COLOUR_PICKER } from './ColourPicker'
import { RemoveDialog } from './RemoveDialog'
import { nameIn, type PersonSeat } from './seats'
import type { RoomControls } from '@/hooks/useRooms'
import { sceneUrl } from '@/lib/scenes'
import { cn } from '@/lib/utils'

const text = t.room.seats

interface SeatRowProps {
  room: Room
  seat: RoomSeat
  me: PersonSeat
  controls: RoomControls
}

/**
 * One place at the table: a chair with what hangs on it, and before it on the wood a card that says
 * who sits there and what you can do about it.
 */
export function SeatRow({ room, seat, me, controls }: SeatRowProps) {
  const isHost = me.occupant.player.user_id === room.host
  const { occupant, colour } = seat
  const isEmpty = occupant.type === 'empty'
  return (
    <li className="relative flex min-w-0 max-w-64 grow basis-[9.25rem] flex-col">
      {/* The table, one board under all the cards of a row. */}
      <span
        aria-hidden
        className="table-edge absolute -inset-x-3 bottom-0 h-auto top-[116px] md:top-[168px] short:top-[84px]"
      />
      <span
        aria-hidden
        className="art relative mx-auto block h-[132px] w-[128px] overflow-clip md:h-[188px] md:w-[180px] short:h-[100px] short:w-[100px]"
      >
        <img
          src={sceneUrl(`chair-${!isEmpty && colour ? colour : 'free'}`)}
          alt=""
          className="absolute inset-x-0 top-0 w-full"
        />
        <span className="absolute inset-x-0 top-[41%] flex justify-center">
          {occupant.type === 'person' ? (
            <PlayerAvatar
              name={occupant.player.display_name || text.unnamed}
              avatar={occupant.player.avatar as Avatar}
              colour={colour ?? undefined}
              large
              className="size-[52px] md:size-[72px] short:size-[42px]"
            />
          ) : (
            occupant.type === 'bot' && (
              <span className="relative">
                <PaintedIcon
                  name="bot"
                  className={cn(
                    'size-[52px] rounded-md border-4 bg-background bg-origin-content outline-2 -outline-offset-1 outline-quill md:size-[72px] short:size-[42px]',
                    colour ? FRAME[colour] : 'border-gold'
                  )}
                />
                {colour && (
                  <Crest seal colour={colour} className="absolute -right-2 -bottom-2 h-[28px]" />
                )}
              </span>
            )
          )}
        </span>
      </span>
      <div
        className={cn(
          'relative mb-3 flex min-w-0 grow flex-col gap-2 p-2.5 text-center short:mb-2 short:p-2',
          isEmpty ? 'rounded-sm border-2 border-dashed border-line-strong' : 'surface-vellum sheet'
        )}
      >
        {occupant.type === 'person' ? (
          <Person room={room} seat={{ ...seat, occupant }} me={me} controls={controls} />
        ) : (
          <Free room={room} seat={seat} isHost={isHost} controls={controls} />
        )}
      </div>
    </li>
  )
}

/** "1", read as "Lugar 1": the order of play. */
function Place({ seat }: { seat: number }) {
  return (
    <>
      <span aria-hidden className="font-display text-xl leading-none text-gold-ink">
        {seat + 1}
      </span>
      <span className="sr-only">{text.number(seat)}</span>
    </>
  )
}

function Person({ room, seat, me, controls }: Omit<SeatRowProps, 'seat'> & { seat: PersonSeat }) {
  const { player, ready, connected } = seat.occupant
  const isMe = seat.seat === me.seat
  const hostsRoom = player.user_id === room.host
  const canManage = me.occupant.player.user_id === room.host && !isMe
  const name = player.display_name || text.unnamed
  const { names, unset } = t.room.colour
  const guest = player.is_guest ? [text.guest] : []
  return (
    <>
      <div className="min-w-0 grow">
        <p className="leading-tight">
          <Place seat={seat.seat} /> <span className="text-lg leading-tight font-bold">{name}</span>
          {isMe && <span className="text-sm text-muted-foreground"> ({text.you})</span>}
        </p>
        {isMe && !seat.colour ? (
          <ChooseColour />
        ) : (
          <p className="text-sm text-muted-foreground">
            {[seat.colour ? names[seat.colour] : unset, ...guest].join(' · ')}
          </p>
        )}
      </div>
      <div className="flex min-h-touch flex-wrap items-center justify-center gap-1">
        {!connected && !isMe ? (
          <Badge variant="danger">{text.offline}</Badge>
        ) : (
          <Badge variant={ready && !hostsRoom ? 'success' : 'neutral'}>
            {hostsRoom ? (
              <>
                <CrownIcon aria-hidden />
                {text.host}
              </>
            ) : ready ? (
              <>
                <CheckIcon aria-hidden />
                {text.ready}
              </>
            ) : (
              text.notReady
            )}
          </Badge>
        )}
        {!isMe && <AddPerson person={player} />}
        {canManage && <HostOptions name={nameIn(room, seat)} seat={seat} controls={controls} />}
      </div>
    </>
  )
}

/** On a phone the colours are below the edge of the screen: this leads there. */
function ChooseColour() {
  const show = () => {
    const picker = document.getElementById(COLOUR_PICKER)
    picker?.scrollIntoView({ block: 'center' })
    picker?.querySelector<HTMLInputElement>('input:enabled')?.focus({ preventScroll: true })
  }
  return (
    <button
      type="button"
      onClick={show}
      className="focus-ring relative inline-flex items-center gap-1 rounded-sm text-left text-sm text-link underline underline-offset-4 after:absolute after:-inset-x-2 after:-inset-y-3"
    >
      {t.room.colour.choose}
      <ArrowDownIcon aria-hidden className="size-4 shrink-0" />
    </button>
  )
}

function HostOptions({
  name,
  seat,
  controls,
}: {
  name: string
  seat: PersonSeat
  controls: RoomControls
}) {
  const [removing, setRemoving] = useState(false)
  const { user_id } = seat.occupant.player
  // The browser keeps an open popover above everything, dialogs too.
  const andClose = (action: () => void) => (event: React.MouseEvent) => {
    event.currentTarget.closest<HTMLElement>('[popover]')?.hidePopover()
    action()
  }
  return (
    <>
      <Popover
        trigger={<EllipsisVerticalIcon aria-hidden />}
        triggerLabel={text.options(name)}
        size="icon"
        className="w-60 p-2"
      >
        <Button
          variant="ghost"
          className="w-full justify-start"
          onClick={andClose(() => controls.change({ do: 'host', user_id }))}
        >
          <CrownIcon aria-hidden />
          {text.makeHost}
        </Button>
        <Button
          variant="ghost"
          className="w-full justify-start text-link"
          onClick={andClose(() => setRemoving(true))}
        >
          <UserXIcon aria-hidden />
          {text.remove}
        </Button>
      </Popover>
      <RemoveDialog
        name={name}
        open={removing}
        onOpenChange={setRemoving}
        onConfirm={() => controls.change({ do: 'remove', user_id })}
      />
    </>
  )
}

/** A place without a person: free, or held by a bot. */
function Free({
  room,
  seat,
  isHost,
  controls,
}: {
  room: Room
  seat: RoomSeat
  isHost: boolean
  controls: RoomControls
}) {
  const { occupant } = seat
  const isBot = occupant.type === 'bot'
  const { bots } = room.settings
  const isBusy = (action: 'seat' | 'addBot' | 'removeBot') =>
    controls.pending?.do === action && controls.pending.seat === seat.seat

  return (
    <>
      <p className={cn('min-w-0 grow leading-tight', !isBot && 'text-muted-foreground')}>
        <Place seat={seat.seat} />{' '}
        <span className={isBot ? 'text-lg leading-tight font-bold' : ''}>
          {isBot ? text.bot(t.room.settings.bots.levels[occupant.level]) : text.empty}
        </span>
      </p>
      {!isBot && (
        <Button
          variant="outline"
          aria-label={text.sitAt(seat.seat)}
          className="px-2 text-sm"
          loading={isBusy('seat')}
          onClick={() => controls.change({ do: 'seat', seat: seat.seat })}
        >
          {text.sit}
        </Button>
      )}
      {isHost &&
        (isBot ? (
          <Button
            variant="ghost"
            aria-label={text.removeBotAt(seat.seat)}
            className="px-2 text-sm"
            loading={isBusy('removeBot')}
            onClick={() => controls.change({ do: 'removeBot', seat: seat.seat })}
          >
            <XIcon aria-hidden />
            {text.removeBot}
          </Button>
        ) : (
          bots && (
            <Button
              variant="outline"
              aria-label={text.addBotAt(seat.seat)}
              className="px-2 text-sm"
              loading={isBusy('addBot')}
              onClick={() =>
                controls.change({
                  do: 'addBot',
                  seat: seat.seat,
                  level: bots,
                })
              }
            >
              <PlusIcon aria-hidden />
              {text.addBot}
            </Button>
          )
        ))}
    </>
  )
}
