import { Switch } from '@/components/ui/checkbox'
import { useAllowSpectators, useMakePublic, useSpectators } from '@/hooks/useSpectators'
import { t } from '@/i18n/es'
import type { Room } from '@/lib/socket/messages'

const text = { public: t.room.public.setting, spectators: t.spectator.setting }

/** Who finds the room and who may watch. They have their own requests: the room itself does not say. */
export function RoomAccess({ room, isHost }: { room: Room; isHost: boolean }) {
  const { data } = useSpectators(room.room_id, room.version)
  const makePublic = useMakePublic(room.room_id, room.version)
  const allow = useAllowSpectators(room.room_id, room.version)
  if (!data) return null
  const isPublic = makePublic.isPending ? makePublic.variables : data.public
  const allowed = allow.isPending ? allow.variables : data.allowed
  const seconds = Math.round(data.delay_ms / 1000)
  return (
    <>
      <Setting
        text={text.public}
        note={isPublic ? text.public.on : text.public.off}
        checked={isPublic}
        onChange={isHost ? makePublic.mutate : undefined}
      />
      <Setting
        text={text.spectators}
        note={allowed ? text.spectators.on(seconds, isPublic) : text.spectators.off}
        checked={allowed}
        onChange={isHost ? allow.mutate : undefined}
      />
    </>
  )
}

interface SettingProps {
  text: { label: string; allow: string; yes: string; no: string }
  note: string
  checked: boolean
  /** Only for the host. The others read it. */
  onChange?: (checked: boolean) => void
}

function Setting({ text, note, checked, onChange }: SettingProps) {
  if (onChange) {
    return (
      <Switch
        label={text.allow}
        description={note}
        checked={checked}
        onChange={event => onChange(event.currentTarget.checked)}
      />
    )
  }
  return (
    <dl className="flex flex-wrap justify-between gap-x-3 border-t border-line pt-2.5">
      <dt className="text-muted-foreground">{text.label}</dt>
      <dd className="font-bold">{checked ? text.yes : text.no}</dd>
      <dd className="basis-full text-sm text-muted-foreground">{note}</dd>
    </dl>
  )
}
