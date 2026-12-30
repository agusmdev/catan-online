import { EyeIcon } from 'lucide-react'
import { t } from '@/i18n/es'

const text = t.spectator.table

/** In place of the actions: that one only watches, and how late. */
export function SpectatorNote({ delayMs }: { delayMs: number }) {
  return (
    <div role="note" className="flex min-h-14 flex-1 items-center justify-center gap-3 px-2">
      <EyeIcon aria-hidden className="size-7 shrink-0 text-gold-ink" />
      <div className="min-w-0">
        <p className="font-display text-xl leading-tight">{text.title}</p>
        <p className="text-sm text-muted-foreground">
          {delayMs > 0 ? text.delay(Math.round(delayMs / 1000)) : text.live}
        </p>
      </div>
    </div>
  )
}
