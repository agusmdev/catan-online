import { ArrowDownIcon } from 'lucide-react'
import { Crest } from '@/components/Crest'
import { Button } from '@/components/ui/button'
import type { useChat } from '@/hooks/useChat'
import { t } from '@/i18n/es'
import type { Colour } from '@/lib/engine/contract'
import type { ChatMessage, Uuid } from '@/lib/socket/messages'
import { cn } from '@/lib/utils'
import { useFollowEnd } from '../useFollowEnd'

const text = t.chat

/** How a person is shown now. Null: they are not at the table any more. */
export type AuthorOf = (userId: Uuid) => { name: string; colour: Colour | null } | null

/** Oldest first. It says nothing aloud: aloud/Announcer does in a game. */
export function Messages({
  messages,
  failed,
  refetch,
  authorOf,
  me,
  empty = text.empty,
}: Pick<ReturnType<typeof useChat>, 'refetch'> & {
  messages: ChatMessage[] | undefined
  failed: boolean
  authorOf: AuthorOf
  /** The user. */
  me: Uuid
  empty?: string
}) {
  const { list, onScroll, isBehind, goToEnd } = useFollowEnd(messages?.at(-1)?.id)
  if (!messages) {
    return failed ? (
      <div role="alert" className="grid justify-items-start gap-2">
        <p>{text.loadFailed}</p>
        <Button variant="secondary" onClick={() => void refetch()}>
          {t.common.retry}
        </Button>
      </div>
    ) : (
      <p className="text-muted-foreground">{text.loading}</p>
    )
  }
  if (messages.length === 0) return <p className="text-muted-foreground">{empty}</p>
  return (
    <div className="relative h-full min-h-0">
      <div
        ref={list}
        role="region"
        aria-label={text.messages}
        // A region that scrolls must be reachable with the keyboard.
        // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
        tabIndex={0}
        onScroll={onScroll}
        className="focus-ring h-full overflow-x-clip overflow-y-auto overscroll-contain rounded-sm"
      >
        <ol className="flex min-h-full flex-col justify-end gap-1 pb-1">
          {messages.map(({ id, player, text: said }, index) => {
            const isMine = player.user_id === me
            const isNext = messages[index - 1]?.player.user_id === player.user_id
            const author = authorOf(player.user_id)
            return (
              <li
                key={id}
                className={cn(
                  'max-w-[88%]',
                  isMine ? 'self-end' : 'self-start',
                  !isNext && 'mt-2 first:mt-0'
                )}
              >
                <p
                  className={cn(
                    'flex items-center gap-1.5 text-sm font-bold',
                    isMine && 'justify-end',
                    // Several in a row have the name once, and a screen reader hears it each time.
                    isNext && 'sr-only'
                  )}
                >
                  {author?.colour && <Crest colour={author.colour} seal className="h-5" />}
                  <span className="min-w-0 wrap-anywhere">
                    {isMine
                      ? text.you
                      : (author?.name ?? (player.display_name || t.status.player.unnamed))}
                  </span>
                </p>
                <p
                  className={cn(
                    'w-fit rounded-md px-2.5 py-1 wrap-anywhere',
                    isMine ? 'ml-auto bg-sunken' : 'border border-line bg-raised'
                  )}
                >
                  {said}
                </p>
              </li>
            )
          })}
        </ol>
      </div>
      {isBehind && (
        <Button
          variant="secondary"
          size="sm"
          onClick={goToEnd}
          className="absolute inset-x-0 bottom-2 mx-auto w-fit"
        >
          <ArrowDownIcon aria-hidden />
          {t.status.log.latest}
        </Button>
      )}
    </div>
  )
}
