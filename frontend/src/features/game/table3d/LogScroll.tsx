import { useId, useRef, useState } from 'react'
import { ScrollTextIcon, XIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'

/**
 * The log of a wide table: a rolled scroll with the last thing that happened on the piece that
 * hangs out. It opens over the table and everything behind it stays usable.
 */
export function LogScroll({ last, children }: { last: string | null; children: React.ReactNode }) {
  const [isOpen, setIsOpen] = useState(false)
  const id = useId()
  const opener = useRef<HTMLButtonElement>(null)
  const close = () => {
    setIsOpen(false)
    opener.current?.focus()
  }
  return (
    <div className="relative min-w-0 flex-1">
      <button
        ref={opener}
        type="button"
        aria-expanded={isOpen}
        aria-controls={id}
        onClick={() => setIsOpen(!isOpen)}
        className="t3-solid focus-ring group flex w-full items-stretch rounded-md text-left"
      >
        <span aria-hidden data-upright className="t3-rod z-piece -my-0.5" />
        <span className="surface-vellum t3-sheet -mx-1 flex min-h-touch min-w-0 flex-1 items-center gap-2 rounded-none px-3 py-1 transition-colors duration-press group-hover:bg-raised">
          <ScrollTextIcon aria-hidden className="size-5 shrink-0 text-muted-foreground" />
          <span className="sr-only">{t.game.screen.log}. </span>
          <span className="line-clamp-2 min-w-0 text-sm leading-4.5">
            {last ?? t.status.log.empty}
          </span>
        </span>
        <span aria-hidden data-upright className="t3-rod z-piece -my-0.5" />
      </button>
      {isOpen && (
        // Escape anywhere in it closes it, as in a dialog; it does not take the focus.
        // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
        <section
          id={id}
          aria-label={t.game.screen.log}
          onKeyDown={event => event.key === 'Escape' && close()}
          className="t3-solid motion-safe:starting:-translate-y-2 absolute inset-x-0 top-0 z-hud transition-[opacity,transform] duration-ui ease-out starting:opacity-0"
        >
          <div aria-hidden className="t3-rod relative z-piece -mx-1.5" />
          <div className="surface-vellum t3-sheet mx-1 -my-1.5 flex h-[min(34rem,70dvh)] flex-col rounded-none px-4 pt-4 pb-5">
            <div className="mb-1 flex items-center justify-between">
              <h2 className="text-xl">{t.game.screen.log}</h2>
              <Button variant="ghost" size="icon" aria-label={t.common.close} onClick={close}>
                <XIcon aria-hidden />
              </Button>
            </div>
            <div className="min-h-0 flex-1">{children}</div>
          </div>
          <div aria-hidden className="t3-rod relative z-piece -mx-1.5" />
        </section>
      )}
    </div>
  )
}
