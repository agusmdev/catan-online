import { Link, useNavigate } from '@tanstack/react-router'
import { Gate } from '@/components/Gate'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Button, buttonVariants } from '@/components/ui/button'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { useJoinRoom, useRoomPreview } from '@/hooks/useRooms'
import { t } from '@/i18n/es'
import { ApiError } from '@/lib/api-client'
import { isWholeCode, normalizeCode, showCode } from './code'
import { JoinFailed } from './JoinFailed'
import type { RoomPreview } from '@/types/room'

const text = t.room.join
const watch = t.spectator.join
/** The code opens nothing for this person. */
const REFUSED = new Set([403, 404, 409, 410, 429])

/** What a friend sees after opening the link: who invites, who they will be, and one tap to join. */
export function JoinPage({ code: typed }: { code: string }) {
  const code = normalizeCode(typed)
  const navigate = useNavigate()
  const { data: user } = useCurrentUser()
  const { mutateAsync, error: joinError } = useJoinRoom()
  const { data: preview, error: previewError } = useRoomPreview(code, isWholeCode(code))
  // Without a connection there is no preview, and entering may still work.
  const refused = previewError instanceof ApiError && REFUSED.has(previewError.status)
  const error = joinError ?? (refused ? previewError : null)
  const isBack = !!preview?.is_player

  const { run, isRunning } = useOneAtATime(async () => {
    const { room_id } = await mutateAsync(code)
    // `replace`: "back" from the room must not offer to join it again.
    await navigate({ to: '/sala/$roomId', params: { roomId: room_id }, replace: true })
  })
  const join = () => void run()

  if (!isWholeCode(code) || error) return <JoinFailed error={error} onRetry={join} />

  return (
    <Gate>
      <div className="p-4 sm:p-6">
        <h1 className="text-3xl break-words text-balance short:text-2xl">
          {!preview
            ? text.title
            : preview.started
              ? watch.startedTitle(preview.host.display_name)
              : text.invitedBy(preview.host.display_name)}
        </h1>
        {preview ? (
          <Inside preview={preview} />
        ) : (
          <p className="mt-1 text-muted-foreground">{text.code(showCode(code))}</p>
        )}
        {preview?.started && !isBack ? (
          <>
            <p className="mt-5 short:mt-3">{watch.started}</p>
            <Link
              to="/mirar/$code"
              params={{ code }}
              className={buttonVariants({ size: 'lg', className: 'mt-5 w-full short:mt-3' })}
            >
              {watch.action}
            </Link>
          </>
        ) : (
          <>
            <div className="mt-5 flex min-h-14 flex-wrap items-center short:mt-3 gap-3">
              {user && (
                <>
                  <PlayerAvatar
                    name={user.display_name}
                    avatar={user.avatar}
                    large
                    className="size-[56px]"
                  />
                  <p className="min-w-0 flex-1 basis-40 text-lg break-words">
                    {text.as(user.display_name)}
                  </p>
                </>
              )}
            </div>
            <Button size="lg" className="mt-5 w-full short:mt-3" loading={isRunning} onClick={join}>
              {text.action}
            </Button>
            {preview?.can_watch && !isBack && (
              <Link
                to="/mirar/$code"
                params={{ code }}
                className={buttonVariants({
                  variant: 'secondary',
                  size: 'lg',
                  className: 'mt-2 w-full',
                })}
              >
                {watch.justWatch}
              </Link>
            )}
            {!isBack && <p className="mt-3 text-sm text-muted-foreground">{text.leavesOther}</p>}
          </>
        )}
      </div>
    </Gate>
  )
}

/** Everybody who is in the room now. */
function Inside({ preview: { host, others, started } }: { preview: RoomPreview }) {
  return (
    <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2">
      <div className="flex gap-1">
        {[host, ...others].map((person, index) => (
          <PlayerAvatar
            key={index}
            name={person.display_name}
            avatar={person.avatar}
            className="size-[40px]"
          />
        ))}
      </div>
      <p className="min-w-0 flex-1 basis-40 break-words text-muted-foreground">
        {others.length
          ? text.inside(others.map(person => person.display_name))
          : // Nobody else will come once it started: the rest are bots.
            !started && text.alone}
      </p>
    </div>
  )
}
