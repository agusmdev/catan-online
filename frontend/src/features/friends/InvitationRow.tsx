import { useNavigate } from '@tanstack/react-router'
import { Button } from '@/components/ui/button'
import { useAcceptInvitation, useDeclineInvitation } from '@/hooks/useFriends'
import { t } from '@/i18n/es'
import type { RoomInvitation } from '@/types/friends'
import { PersonRow } from './PersonRow'

const text = t.friends.invitations

interface InvitationRowProps {
  invitation: RoomInvitation
  /** The player is in a game that runs, so they cannot enter a room yet. */
  isPlaying?: boolean
  /** The player waits in another room, which they would leave. */
  leavesRoom?: boolean
}

/** An invitation to a room and its answers. If it no longer works, the server's reason shows. */
export function InvitationRow({ invitation, isPlaying, leavesRoom }: InvitationRowProps) {
  const navigate = useNavigate()
  const accept = useAcceptInvitation(({ room_id }) =>
    navigate({ to: '/sala/$roomId', params: { roomId: room_id } })
  )
  const decline = useDeclineInvitation()
  const { id, player, people, settings } = invitation
  const name = player.display_name

  return (
    <PersonRow
      person={player}
      title={text.from(name)}
      detail={[
        text.inside(people, settings.players),
        ...(isPlaying ? [text.playing] : leavesRoom ? [text.leavesRoom] : []),
      ].join(' ')}
    >
      {!isPlaying && (
        <Button
          variant="secondary"
          aria-label={text.enterName(name)}
          loading={accept.isPending}
          onClick={() => accept.mutate(id)}
        >
          {text.enter}
        </Button>
      )}
      <Button
        variant="ghost"
        aria-label={text.declineName(name)}
        loading={decline.isPending}
        onClick={() => decline.mutate(id)}
      >
        {text.decline}
      </Button>
    </PersonRow>
  )
}
