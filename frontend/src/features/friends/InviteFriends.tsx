import { Link } from '@tanstack/react-router'
import { Icon } from '@/components/Icon'
import { PaintedIcon } from '@/components/PaintedPicture'
import { Button, buttonVariants } from '@/components/ui/button'
import { EmptyState } from '@/components/ui/empty-state'
import { Sheet, SheetContent, SheetTrigger } from '@/components/ui/sheet'
import { useInvitations, useInviteFriend } from '@/hooks/useFriends'
import { t } from '@/i18n/es'
import type { Uuid } from '@/lib/socket/messages'
import type { Profile } from '@/types/friends'
import { FriendsList } from './FriendsList'

const text = t.friends.invite

interface InviteFriendsProps {
  roomId: Uuid
  /** The people in the room. */
  inside: Uuid[]
  isFull: boolean
}

/** In a room: the player's friends, each with a button that invites them. */
export function InviteFriends(props: InviteFriendsProps) {
  return (
    <Sheet>
      <SheetTrigger asChild>
        <Button variant="secondary" className="w-full">
          <Icon name="invite" />
          {text.open}
        </Button>
      </SheetTrigger>
      <SheetContent title={text.title} description={props.isFull ? text.full : text.text}>
        <Friends {...props} />
      </SheetContent>
    </Sheet>
  )
}

function Friends({ roomId, inside, isFull }: InviteFriendsProps) {
  // Only those to the room where the player sits work, so all of them are to this one.
  const { data: sent } = useInvitations('sent')
  const invited = new Set(sent?.items.map(({ player }) => player.id))
  return (
    <FriendsList
      empty={
        <EmptyState
          icon={<PaintedIcon name="friend" className="size-16" />}
          title={text.empty.title}
          description={text.empty.text}
          action={
            <Link to="/amigos" className={buttonVariants({ variant: 'secondary' })}>
              {text.empty.action}
            </Link>
          }
        />
      }
      action={({ player }) =>
        inside.includes(player.id) ? (
          <p className="text-sm text-muted-foreground">{text.inside}</p>
        ) : invited.has(player.id) ? (
          <p className="flex min-h-touch items-center gap-1 text-sm text-success">
            <Icon name="ready" className="size-4" />
            {text.sent}
          </p>
        ) : (
          !isFull && <InviteButton roomId={roomId} friend={player} />
        )
      }
    />
  )
}

function InviteButton({ roomId, friend }: { roomId: Uuid; friend: Profile }) {
  const invite = useInviteFriend(roomId)
  return (
    <Button
      variant="secondary"
      aria-label={text.actionName(friend.display_name)}
      loading={invite.isPending}
      onClick={() => invite.mutate(friend)}
    >
      {text.action}
    </Button>
  )
}
