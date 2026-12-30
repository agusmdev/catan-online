import { createContext, useContext } from 'react'
import { cn } from '@/lib/utils'

/**
 * What the player must know at once, also under a sheet or a dialog, which hides the lines over the
 * board and over the hand. Table provides it.
 */
export const News = createContext<string | null>(null)

/** That line, for the top of a sheet or a dialog. Only for the eye: aloud/Announcer says it. */
export function NewsLine({ className }: { className?: string }) {
  const news = useContext(News)
  return <p className={cn('text-sm font-bold text-info empty:hidden', className)}>{news}</p>
}
