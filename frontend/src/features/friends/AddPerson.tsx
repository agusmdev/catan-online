import { UserPlusIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useAskFriend, useFriendRequests, useFriends } from '@/hooks/useFriends'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { t } from '@/i18n/es'
import type { Person } from '@/lib/socket/messages'

/** Next to somebody who shares a room or a game with the player: ask them to be friends. */
export function AddPerson({ person }: { person: Person }) {
  const { data: user } = useCurrentUser()
  // Guests cannot have friends, on either side.
  const isPossible = user?.is_guest === false && !person.is_guest && person.user_id !== user.id
  const { friends } = useFriends({ enabled: isPossible })
  const { data: sent } = useFriendRequests('sent', isPossible)
  const ask = useAskFriend()
  if (!isPossible || !friends || !sent) return null
  const isPerson = ({ player }: { player: { id: string } }) => player.id === person.user_id
  if (friends.some(isPerson)) return null
  if (sent.items.some(isPerson)) {
    return <span className="text-sm text-muted-foreground">{t.friends.add.pending}</span>
  }
  return (
    <Button
      variant="ghost"
      size="icon"
      aria-label={t.friends.add.person(person.display_name || t.room.seats.unnamed)}
      loading={ask.isPending}
      onClick={() => ask.mutate({ user_id: person.user_id })}
    >
      <UserPlusIcon aria-hidden />
    </Button>
  )
}
