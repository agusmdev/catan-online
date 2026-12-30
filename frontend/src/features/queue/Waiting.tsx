import { ConnectNow } from '@/components/ConnectNow'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type { User } from '@/types/user'
import { clock, useSecondsSince } from './clock'
import type { Search } from './useSearch'

const text = t.matchmaking.waiting

/** How the server widens the search: backend/app/modules/matchmaking/groups.py. */
const THREE_AFTER = 30 // WS-QUEUE-4
const ANYONE_AFTER = 300

export function Waiting({ user, search }: { user: User; search: Search & { at: 'waiting' } }) {
  const seconds = useSecondsSince(search.waited)
  const { connection } = search
  const isLost = connection === 'reconnecting' || connection === 'restarting'
  const news = seconds < THREE_AFTER ? text.near : seconds < ANYONE_AFTER ? text.wide : text.anyone

  return (
    <div className="grid grid-cols-1 gap-5 short:grid-cols-[auto_minmax(0,1fr)] short:items-center short:gap-x-8 short:gap-y-3">
      <div className="flex flex-col items-center gap-4 text-center short:gap-2">
        <div>
          <p
            role="timer"
            aria-label={text.timer}
            className={cn('font-display text-5xl tabular-nums', isLost && 'text-muted-foreground')}
          >
            {clock(seconds)}
          </p>
          <p aria-hidden className="text-sm text-muted-foreground">
            {text.timer}
          </p>
        </div>
        <ul className="grid w-80 max-w-full grid-cols-[repeat(auto-fit,minmax(4rem,1fr))] gap-2">
          <li className="grid justify-items-center gap-1 text-sm">
            <PlayerAvatar name={user.display_name} avatar={user.avatar} className="size-12" />
            {text.you}
          </li>
          {[1, 2, 3].map(seat => (
            <li
              key={seat}
              className="grid justify-items-center gap-1 text-sm text-muted-foreground"
            >
              <span
                aria-hidden
                className="size-12 rounded-md border-2 border-dashed border-line-strong"
              />
              {seat === 3 && seconds >= THREE_AFTER ? text.seatOptional : text.seat}
            </li>
          ))}
        </ul>
      </div>
      <div className="space-y-3">
        {/* It changes twice in a search, so a screen reader hears it and nothing else. */}
        <div role="status">
          {isLost ? (
            <p>
              <span className="font-bold text-link">{t.connection.note[connection]}</span>{' '}
              {text.keepsPlace}
            </p>
          ) : (
            <p className="font-bold">{news}</p>
          )}
        </div>
        {isLost && <ConnectNow />}
        <p className="text-muted-foreground">{text.stay}</p>
        <Button
          variant="secondary"
          className="max-sm:w-full"
          loading={search.isBusy}
          onClick={search.stop}
        >
          {text.leave}
        </Button>
      </div>
    </div>
  )
}
