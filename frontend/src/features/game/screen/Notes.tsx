import { ConnectNow } from '@/components/ConnectNow'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { reloadNow } from '@/lib/reload'
import type { Connection } from '@/lib/socket/hooks'
import { cn } from '@/lib/utils'

/** One line that floats over the board. */
export function Note({ className, children }: { className?: string; children: React.ReactNode }) {
  return (
    <div
      className={cn(
        'surface-vellum pointer-events-auto flex max-w-full items-center gap-2 rounded-md border border-line-strong py-1.5 pr-2 pl-3 text-sm shadow-float',
        className
      )}
    >
      {children}
    </div>
  )
}

interface NotesProps {
  connection: Connection
  /** The rules engine gave no answer for this view. */
  failed: boolean
  children?: React.ReactNode
}

/** What is going on, over the top of the board, which stays as it was and keeps its size. */
export function Notes({ connection, failed, children }: NotesProps) {
  const isLost = connection === 'reconnecting' || connection === 'restarting'
  return (
    <div
      // aloud/Announcer says it when the line is lost, also under a sheet.
      role={isLost ? undefined : 'status'}
      className="pointer-events-none absolute inset-x-2 top-2 z-hud grid justify-items-center gap-2"
    >
      {isLost ? (
        // A line that comes back at once is no news.
        <Note className="animate-fade-in [animation-delay:600ms] [animation-fill-mode:both]">
          {t.connection.note[connection]}
          <ConnectNow />
        </Note>
      ) : failed ? (
        <Note>
          {t.game.screen.noRules.text}
          <Button size="sm" variant="secondary" onClick={reloadNow}>
            {t.game.screen.noRules.reload}
          </Button>
        </Note>
      ) : (
        children
      )}
    </div>
  )
}
