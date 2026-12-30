import { Link } from '@tanstack/react-router'
import { PaintedIcon } from '@/components/PaintedPicture'
import { Button, buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { EmptyState } from '@/components/ui/empty-state'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'

type DeadEnd = 'replaced' | 'stopped' | 'outdated' | 'gameNotFound' | 'watchingEnded'

const ICON = {
  replaced: 'connection',
  stopped: 'paused',
  outdated: 'timer',
  gameNotFound: 'door-closed',
  watchingEnded: 'spectator',
} as const satisfies Record<DeadEnd, string>

/** The game cannot go on by itself: says why, with the one button that helps. */
export function ConnectionScreen({ why, onAction }: { why: DeadEnd; onAction: () => void }) {
  const text = t.connection[why]
  // To ask again seldom helps with a wrong address.
  const isGone = why === 'gameNotFound'
  return (
    <div className="grid h-full place-items-center overflow-y-auto p-4">
      <Card className="w-full max-w-md" role="alert">
        <EmptyState
          icon={<PaintedIcon name={ICON[why]} className="size-16" />}
          title={text.title}
          description={text.description}
          action={
            // On a phone the main one is above.
            <div
              className={cn(
                'flex items-center justify-center gap-2',
                isGone ? 'flex-wrap' : 'flex-wrap-reverse'
              )}
            >
              <Link
                to="/home"
                className={buttonVariants({ variant: isGone ? 'default' : 'ghost' })}
              >
                {t.errors.notFound.backHome}
              </Link>
              <Button variant={isGone ? 'ghost' : 'default'} onClick={onAction}>
                {text.action}
              </Button>
            </div>
          }
        />
      </Card>
    </div>
  )
}
