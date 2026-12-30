import { PaintedIcon } from '@/components/PaintedPicture'
import { Card } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { useFriendRequests, useInvitations } from '@/hooks/useFriends'
import { PersonDialog } from '@/features/moderation/PersonDialog'
import { t } from '@/i18n/es'
import { AddFriendForm, OwnCode } from './AddFriend'
import { FriendsList, RemoveFriend } from './FriendsList'
import { GuestUpgrade } from './GuestUpgrade'
import { InvitationRow } from './InvitationRow'
import { RequestRow, SentRequestRow } from './RequestRow'

const text = t.friends

/** Who waits for an answer first, then the friends, and the ways to find more. */
export function FriendsPage() {
  const { data: invitations } = useInvitations('received')
  const { data: received } = useFriendRequests('received')
  const { data: sent } = useFriendRequests('sent')
  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1fr)_20rem] lg:items-start lg:gap-6">
      <div className="space-y-4 lg:space-y-6">
        <Group title={text.invitations.title} items={invitations?.items}>
          {invitation => <InvitationRow key={invitation.id} invitation={invitation} />}
        </Group>
        <Group title={text.requests.received} items={received?.items}>
          {({ player }) => <RequestRow key={player.id} person={player} />}
        </Group>
        <Card className="p-4 pb-1 sm:p-6 sm:pb-3">
          <h2 className="text-2xl">{text.list.title}</h2>
          <FriendsList
            action={({ player }) => (
              <>
                <RemoveFriend friend={player} />
                <PersonDialog person={{ id: player.id, name: player.display_name }} />
              </>
            )}
          />
        </Card>
        <Group title={text.requests.sent} items={sent?.items}>
          {({ player }) => <SentRequestRow key={player.id} person={player} />}
        </Group>
      </div>
      <Card className="divide-y divide-line *:p-4 *:sm:p-5">
        <section>
          <h2 className="mb-2 text-2xl">{text.add.title}</h2>
          <AddFriendForm />
        </section>
        <section>
          <h2 className="text-2xl">{text.code.title}</h2>
          <p className="mt-1 text-muted-foreground">{text.code.text}</p>
          <OwnCode />
        </section>
      </Card>
    </div>
  )
}

function Group<Item>({
  title,
  items,
  children,
}: {
  title: string
  items: Item[] | undefined
  children: (item: Item) => React.ReactNode
}) {
  if (!items?.length) return null
  return (
    <Card className="p-4 pb-1 sm:p-6 sm:pb-3">
      <h2 className="text-2xl">{title}</h2>
      <div className="divide-y divide-line">{items.map(children)}</div>
    </Card>
  )
}

/** Guests have no friends on the server: what they can do, and how to get an account. */
export function GuestFriends() {
  return (
    <Card className="max-w-2xl">
      <EmptyState
        icon={<PaintedIcon name="friend" className="size-12" />}
        title={text.guest.title}
        description={text.guest.can}
      />
      <GuestUpgrade text={text.guest.upgradeText} className="border-t border-line p-4 sm:p-6" />
    </Card>
  )
}
