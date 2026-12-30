import { createFileRoute } from '@tanstack/react-router'
import { toastFailure } from '@/features/game/screen/failures'
import { GameScreen } from '@/features/game/screen/GameScreen'
import { Watchers } from '@/features/game/screen/Watchers'
import { react, resumePlay, sendMove, tryAgain, useFailures, useGame } from '@/lib/socket/hooks'

export const Route = createFileRoute('/_authed/partida/$gameId')({ component: GamePage })

const actions = { sendMove, resumePlay, react, tryAgain }

function GamePage() {
  const { gameId } = Route.useParams()
  const live = useGame(gameId)
  useFailures(toastFailure)
  const { game } = live
  const isPlayer = game?.view.type === 'seat' && !game.ranked && !game.outcome
  return (
    <GameScreen
      live={live}
      actions={actions}
      corner={isPlayer && <Watchers gameId={gameId} />}
      withChat
    />
  )
}
