import { Link } from '@tanstack/react-router'
import { Button, buttonVariants } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { ApiError } from '@/lib/api-client'
import { getErrorMessage } from '@/lib/error-handler'
import { OpenGameLink } from '../game/OpenGameLink'
import { DeadEnd } from './DeadEnd'

const text = t.room.end

const REASONS = new Map<
  string,
  | 'wrongCode'
  | 'full'
  | 'started'
  | 'playing'
  | 'closed'
  | 'removed'
  | 'tooMany'
  | 'noSpectators'
  | 'crowded'
>([
  ['room_not_found', 'wrongCode'],
  ['validation_error', 'wrongCode'],
  ['room_closed', 'closed'],
  ['removed_from_room', 'removed'],
  ['room_full', 'full'],
  ['room_started', 'started'],
  ['already_playing', 'playing'],
  ['too_many_wrong_codes', 'tooMany'],
  ['spectators_not_allowed', 'noSpectators'],
  ['too_many_spectators', 'crowded'],
])

interface JoinFailedProps {
  /** None: the code is too short. */
  error: Error | null
  onRetry: () => void
  /** They only wanted to watch, so they had no seat to lose. */
  watching?: boolean
}

/** Why the code did not open the room, and the way on that fits. */
export function JoinFailed({ error, onRetry, watching = false }: JoinFailedProps) {
  const code = error instanceof ApiError ? (error.code ?? '') : ''
  const reason = error ? REASONS.get(code) : 'wrongCode'
  const ended = t.connection.watchingEnded
  const end =
    watching && reason === 'removed'
      ? { title: ended.title, text: ended.description }
      : reason
        ? text[reason]
        : { ...text.failed, text: getErrorMessage(error) }
  const canRetry = reason === undefined || reason === 'full' || reason === 'crowded'
  // The home page makes rooms and takes codes.
  const onHome = {
    wrongCode: text.enterCode,
    full: text.create,
    closed: text.create,
    removed: text.create,
    started: text.create,
    tooMany: text.home,
    noSpectators: text.create,
    crowded: text.home,
  }
  return (
    <DeadEnd title={end.title} text={end.text}>
      {reason === 'playing' ? (
        <OpenGameLink />
      ) : (
        <Link to="/home" className={buttonVariants({ variant: canRetry ? 'ghost' : 'default' })}>
          {reason ? onHome[reason] : text.home}
        </Link>
      )}
      {canRetry && <Button onClick={onRetry}>{text.retry}</Button>}
    </DeadEnd>
  )
}
