import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Button } from '@/components/ui/button'
import { useLetBack, useRemovedPeople } from '@/hooks/useRooms'
import { t } from '@/i18n/es'
import type { Uuid } from '@/lib/socket/messages'

const text = t.room.removed

/** For the host, under the seats: whom somebody took out, and the way to let them in again. */
export function RemovedPeople({ roomId }: { roomId: Uuid }) {
  const { data: people } = useRemovedPeople(roomId)
  const { mutate, isPending, variables } = useLetBack(roomId)
  if (!people?.length) return null
  return (
    <section className="mt-4 border-t border-line pt-4">
      <h3 className="text-sm font-bold">{text.title}</h3>
      <p className="text-sm text-muted-foreground">{text.text}</p>
      <ul>
        {people.map(person => (
          <li key={person.id} className="flex flex-wrap items-center gap-3 pt-3">
            <PlayerAvatar
              name={person.display_name}
              avatar={person.avatar}
              className="size-[40px]"
            />
            <p className="min-w-0 flex-1 basis-32 break-words">{person.display_name}</p>
            <Button
              variant="outline"
              size="sm"
              aria-label={text.letBackName(person.display_name)}
              loading={isPending && variables === person.id}
              onClick={() => mutate(person.id)}
            >
              {text.letBack}
            </Button>
          </li>
        ))}
      </ul>
    </section>
  )
}
