import { useState } from 'react'
import { CountMark } from '@/components/CountMark'
import { Icon } from '@/components/Icon'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent } from '@/components/ui/sheet'
import { useFriendRequests, useInvitations, useWaitingCount } from '@/hooks/useFriends'
import { t } from '@/i18n/es'
import { InvitationRow } from './InvitationRow'
import { RequestRow } from './RequestRow'

const text = t.friends.news

/** How many people wait, on the corner of a button. */
export function WaitingMark({ className }: { className?: string }) {
  const waiting = useWaitingCount()
  if (waiting === 0) return null
  return <CountMark className={className}>{t.friends.waiting(waiting)}</CountMark>
}

/** Invitations and requests during a game. Nothing when nobody waits. */
export function GameNewsList({ isPlaying }: { isPlaying: boolean }) {
  const { data: invitations } = useInvitations('received')
  const { data: requests } = useFriendRequests('received')
  const isEmpty = !invitations?.items.length && !requests?.items.length
  if (isEmpty) return null
  return (
    <section aria-label={text.title} className="mb-3 divide-y divide-line border-b border-line">
      {invitations?.items.map(invitation => (
        <InvitationRow key={invitation.id} invitation={invitation} isPlaying={isPlaying} />
      ))}
      {requests?.items.map(({ player }) => (
        <RequestRow key={player.id} person={player} title={text.asked(player.display_name)} />
      ))}
    </section>
  )
}

/** For the top bar of a wide game screen: a button that is there only while somebody waits. */
export function GameNewsButton({ isPlaying }: { isPlaying: boolean }) {
  const waiting = useWaitingCount()
  const [open, setOpen] = useState(false)
  return (
    <>
      {waiting > 0 && (
        <Button
          variant="ghost"
          size="icon"
          aria-label={text.inGame(waiting)}
          onClick={() => setOpen(true)}
        >
          <Icon name="friend" />
          <WaitingMark />
        </Button>
      )}
      <Sheet open={open && waiting > 0} onOpenChange={setOpen}>
        <SheetContent title={text.title}>
          <GameNewsList isPlaying={isPlaying} />
        </SheetContent>
      </Sheet>
    </>
  )
}
