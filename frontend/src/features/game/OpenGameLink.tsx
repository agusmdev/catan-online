import { Link } from '@tanstack/react-router'
import { buttonVariants } from '@/components/ui/button'
import { useGames } from '@/hooks/useGames'
import { t } from '@/i18n/es'

/**
 * For whoever is refused because they play already (`already_playing`): straight into that game.
 * Until it is known, the home page, which lists it.
 */
export function OpenGameLink() {
  const { data } = useGames('open')
  const game = data?.items.find(({ status }) => status === 'running')
  const className = buttonVariants()
  return game ? (
    <Link to="/partida/$gameId" params={{ gameId: game.id }} className={className}>
      {t.room.end.openGame}
    </Link>
  ) : (
    <Link to="/home" className={className}>
      {t.room.end.openGame}
    </Link>
  )
}
