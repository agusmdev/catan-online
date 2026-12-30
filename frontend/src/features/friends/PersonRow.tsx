import { PlayerAvatar } from '@/components/PlayerAvatar'
import type { Profile } from '@/types/friends'

/** A person, a line about them, and what the player can do. With large text the buttons wrap. */
export function PersonRow({
  person,
  title = person.display_name,
  detail,
  children,
}: {
  person: Profile
  title?: string
  detail?: React.ReactNode
  children?: React.ReactNode
}) {
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2 py-3">
      <PlayerAvatar name={person.display_name} avatar={person.avatar} className="size-[44px]" />
      <div className="min-w-0 flex-1 basis-32">
        <p className="leading-tight font-bold break-words">{title}</p>
        {detail && <p className="text-sm text-muted-foreground">{detail}</p>}
      </div>
      {children && <div className="flex flex-wrap items-center gap-2">{children}</div>}
    </div>
  )
}
