import { UserXIcon } from 'lucide-react'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { PaintedIcon } from '@/components/PaintedPicture'
import { LoadError } from '@/components/LoadError'
import { Button } from '@/components/ui/button'
import { EmptyState } from '@/components/ui/empty-state'
import { Skeleton } from '@/components/ui/skeleton'
import { useFriends, useRemoveFriend } from '@/hooks/useFriends'
import { t } from '@/i18n/es'
import type { Friend, Presence, Profile } from '@/types/friends'
import { PersonRow } from './PersonRow'

const text = t.friends

const NEAREST: Presence[] = ['online', 'in_room', 'in_game', 'offline']

/**
 * The player's friends, first those who can play now. It loads, fails and grows by itself. `empty`
 * is what shows when there are none.
 */
export function FriendsList({
  empty = <EmptyState icon={<PaintedIcon name="friend" className="size-16" />} title={text.list.empty.title} description={text.list.empty.text} />, // prettier-ignore
  action,
}: {
  empty?: React.ReactNode
  action: (friend: Friend) => React.ReactNode
}) {
  const { friends, error, refetch, hasNextPage, isFetchingNextPage, fetchNextPage } = useFriends({
    live: true,
  })
  if (!friends) {
    return error ? (
      <LoadError title={text.loadFailed} error={error} onRetry={() => void refetch()} />
    ) : (
      <div aria-busy className="space-y-3 py-3">
        <p className="sr-only">{text.loading}</p>
        <Skeleton className="h-12" />
        <Skeleton className="h-12" />
      </div>
    )
  }
  if (friends.length === 0) return empty
  // The names stay in the order of the server inside each group.
  const nearest = [...friends].sort(
    (a, b) => NEAREST.indexOf(a.presence) - NEAREST.indexOf(b.presence)
  )
  return (
    <>
      <ul className="divide-y divide-line">
        {nearest.map(friend => (
          <li key={friend.player.id}>
            <PersonRow
              person={friend.player}
              detail={
                <span className={friend.presence === 'offline' ? undefined : 'text-success'}>
                  {text.list.presence[friend.presence]}
                </span>
              }
            >
              {action(friend)}
            </PersonRow>
          </li>
        ))}
      </ul>
      {hasNextPage && (
        <Button
          variant="ghost"
          className="w-full"
          loading={isFetchingNextPage}
          onClick={() => void fetchNextPage()}
        >
          {text.list.more}
        </Button>
      )}
    </>
  )
}

export function RemoveFriend({ friend }: { friend: Profile }) {
  const remove = useRemoveFriend()
  const name = friend.display_name
  return (
    <ConfirmDialog
      trigger={
        <Button
          variant="ghost"
          size="icon"
          aria-label={text.remove.action(name)}
          loading={remove.isPending}
        >
          <UserXIcon aria-hidden />
        </Button>
      }
      title={text.remove.title(name)}
      description={text.remove.text}
      confirmLabel={text.remove.confirm}
      cancelLabel={text.remove.cancel}
      closeAtOnce
      onConfirm={() => remove.mutate(friend)}
    />
  )
}
