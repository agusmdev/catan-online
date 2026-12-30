import { Link } from '@tanstack/react-router'
import { buttonVariants } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'

const text = t.ranking.matches

interface GameLinksProps {
  gameId: string
  finishedAt: string
  className?: string
}

/** From a finished game in a list to its numbers and its replay. */
export function GameLinks({ gameId, finishedAt, className }: GameLinksProps) {
  const link = cn(buttonVariants({ variant: 'link', size: 'sm' }), 'px-0')
  return (
    <p className={cn('flex flex-wrap gap-x-5', className)}>
      <Link
        to="/partida/$gameId/resumen"
        params={{ gameId }}
        aria-label={text.summary.label(finishedAt)}
        className={link}
      >
        {text.summary.action}
      </Link>
      <Link
        to="/partida/$gameId/repeticion"
        params={{ gameId }}
        aria-label={text.replay.label(finishedAt)}
        className={link}
      >
        {text.replay.action}
      </Link>
    </p>
  )
}
