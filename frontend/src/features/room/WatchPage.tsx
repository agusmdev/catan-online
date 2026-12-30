import { useEffect, useState } from 'react'
import { Link, useNavigate } from '@tanstack/react-router'
import { buttonVariants } from '@/components/ui/button'
import { Gate } from '@/components/Gate'
import { PaintedIcon } from '@/components/PaintedPicture'
import { EmptyState } from '@/components/ui/empty-state'
import { useWatchRoom } from '@/hooks/useSpectators'
import { t } from '@/i18n/es'
import { isWholeCode, normalizeCode } from './code'
import { JoinFailed } from './JoinFailed'

const text = t.spectator.wait

/** From the link to the table of somebody who only watches: it opens when there is something to see. */
export function WatchPage({ code: typed }: { code: string }) {
  const code = normalizeCode(typed)
  const navigate = useNavigate()
  const { data, error, dataUpdatedAt, refetch } = useWatchRoom(code, isWholeCode(code))
  const opensAt = data && data.opens_in_ms !== null ? dataUpdatedAt + data.opens_in_ms : null
  const left = useSecondsUntil(opensAt)

  useEffect(() => {
    // `replace`: "back" from the game must not come here and be sent forward again.
    if (data?.is_player && data.opens_in_ms === null) {
      void navigate({ to: '/sala/$roomId', params: { roomId: data.game_id }, replace: true })
    } else if (data && (data.is_player || left === 0)) {
      void navigate({ to: '/partida/$gameId', params: { gameId: data.game_id }, replace: true })
    }
  }, [data, left, navigate])

  if (!isWholeCode(code) || error) {
    return <JoinFailed watching error={error} onRetry={() => void refetch()} />
  }
  if (!data || data.is_player || left === 0) {
    return (
      <p role="status" className="px-4 pt-40 text-center font-display text-2xl">
        {text.loading}
      </p>
    )
  }
  const delay = Math.round(data.delay_ms / 1000)
  return (
    <Gate>
      <EmptyState
        icon={<PaintedIcon name="spectator" className="size-12" />}
        title={left === null ? text.title : text.soonTitle}
        description={left === null ? text.text(delay) : text.soon(delay, left)}
        action={
          <Link to="/home" className={buttonVariants({ variant: 'ghost' })}>
            {text.home}
          </Link>
        }
      />
    </Gate>
  )
}

/** Whole seconds until a `Date.now()`, 0 once it came. Null while there is none. */
function useSecondsUntil(moment: number | null): number | null {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    // Also while there is none: the first number must be right.
    const timer = setInterval(() => setNow(Date.now()), 500)
    return () => clearInterval(timer)
  }, [])
  return moment === null ? null : Math.max(0, Math.ceil((moment - now) / 1000))
}
