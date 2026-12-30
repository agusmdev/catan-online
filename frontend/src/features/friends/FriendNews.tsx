import { useState } from 'react'
import { Link, useLocation, useNavigate } from '@tanstack/react-router'
import { useQueryClient, type QueryKey } from '@tanstack/react-query'
import { XIcon } from 'lucide-react'
import { toast } from 'sonner'
import { Button, buttonVariants } from '@/components/ui/button'
import { toastFriend, useHasFriends, useInvitations } from '@/hooks/useFriends'
import { t } from '@/i18n/es'
import { queryKeys } from '@/lib/query-keys'
import { useNews } from '@/lib/socket/hooks'
import type { NewsMessage } from '@/lib/socket/machine'
import type { FriendRequest, Page } from '@/types/friends'
import { InvitationRow } from './InvitationRow'

const text = t.friends

/** The buttons of a toast go below its text, as high as every other button. */
const TOAST_LOOK = {
  toast: 'flex-wrap! justify-end!',
  content: 'basis-4/5! grow!',
  actionButton:
    'ml-0! h-touch! border! border-solid! border-line-strong! bg-raised! px-4! text-base! text-foreground!',
}

/**
 * On every page: hears the news of friends, and shows an invitation until it is answered, hidden or
 * over. In a game it shows nothing by itself: there `GameNews` has a place for it (WS-NEWS-5).
 */
export function FriendNews() {
  const { pathname } = useLocation()
  // The lessons are on the same table, with no place for news: they show on the next page.
  const isGame = pathname.startsWith('/partida/') || pathname === '/aprender'
  useFriendNews(isGame, pathname === '/amigos')
  return isGame || pathname === '/amigos' ? null : (
    <InvitationNotice isInRoom={pathname.startsWith('/sala/')} />
  )
}

function useFriendNews(isGame: boolean, isFriendsPage: boolean) {
  const hasFriends = useHasFriends()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const askAgain = (queryKey: QueryKey) => void queryClient.invalidateQueries({ queryKey })

  const onNews = (message: NewsMessage) => {
    const { all, invitations, requests } = queryKeys.friends
    if (message.type === 'room_invitation' || message.type === 'room_invitation_ended') {
      return askAgain(invitations())
    }
    const { user_id, display_name } = message.player
    if (message.type === 'friend_added') {
      askAgain(all)
      if (!isGame) toastFriend(display_name, user_id)
      return
    }
    const known = queryClient.getQueryData<Page<FriendRequest>>(requests('received'))
    askAgain(requests())
    if (isGame || isFriendsPage || known?.items.some(({ player }) => player.id === user_id)) return
    toast.info(text.news.asked(display_name), {
      id: `friend-${user_id}`,
      classNames: TOAST_LOOK,
      action: { label: text.news.see, onClick: () => void navigate({ to: '/amigos' }) },
    })
  }
  // WS-NEWS-3
  useNews(hasFriends, onNews, () => askAgain(queryKeys.friends.all))
}

/** The newest invitation, under the header or in the corner of a wide screen. */
function InvitationNotice({ isInRoom }: { isInRoom: boolean }) {
  const { data } = useInvitations('received')
  const [hidden, setHidden] = useState<ReadonlySet<string>>(new Set())
  // Sent again after an hour, it is a new one.
  const keyOf = ({ id, sent_at }: { id: string; sent_at: string }) => `${id} ${sent_at}`
  const shown = data?.items.filter(invitation => !hidden.has(keyOf(invitation))) ?? []
  const [first, ...others] = shown

  return (
    <div role="status" className="contents">
      {first && (
        <section
          aria-label={text.invitations.title}
          className="surface-vellum animate-fade-in fixed inset-x-3 top-20 z-hud max-h-[50dvh] overflow-y-auto rounded-lg border border-line-strong py-1 pr-1 pl-4 shadow-float sm:left-auto sm:w-104 lg:top-auto lg:right-6 lg:bottom-6"
        >
          <Button
            variant="ghost"
            size="icon"
            aria-label={text.invitations.hide}
            className="float-right"
            onClick={() => setHidden(new Set([...hidden, ...shown.map(keyOf)]))}
          >
            <XIcon aria-hidden />
          </Button>
          <InvitationRow key={first.id} invitation={first} leavesRoom={isInRoom} />
          {others.length > 0 && (
            <Link to="/amigos" className={buttonVariants({ variant: 'link', className: 'px-0' })}>
              {text.invitations.more(others.length)}
            </Link>
          )}
        </section>
      )}
    </div>
  )
}
