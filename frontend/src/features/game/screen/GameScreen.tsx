import { Suspense } from 'react'
import { ConnectNow } from '@/components/ConnectNow'
import { WithExpansion } from '@/features/expansions/WithExpansion'
import { t } from '@/i18n/es'
import type { Move } from '@/lib/engine/contract'
import type { LoadRules } from '@/lib/engine/useLegalMoves'
import type { LiveGame } from '@/lib/socket/hooks'
import type { Reaction } from '@/lib/socket/messages'
import { Announcer } from '../aloud/Announcer'
import { FocusKeeper } from '../keyboard/FocusKeeper'
import { ConnectionScreen } from './ConnectionScreen'
import { Table } from './Table'

export interface GameActions {
  sendMove: (move: Move) => void
  resumePlay: () => void
  react: (reaction: Reaction) => void
  tryAgain: () => void
}

export interface GameScreenProps {
  live: LiveGame
  actions: GameActions
  /** Over a corner of the board. */
  corner?: React.ReactNode
  /** The players can write to each other: a game on the server, and not an example. */
  withChat?: boolean
  /** Only for the pages for developers: see `useLegalMoves`. */
  loadRules?: LoadRules
}

/**
 * The whole window during a game: DESIGN.md, "Screens", and useLayout.ts. It gets everything by
 * props, so the developer page can show any state of it.
 */
export function GameScreen({ live, actions, corner, withChat, loadRules }: GameScreenProps) {
  const { connection, following, game } = live
  const isDeadEnd =
    connection === 'replaced' || connection === 'stopped' || connection === 'outdated'

  return (
    <div data-whole-window className="surface-table oak fixed inset-0 z-nav overflow-hidden">
      <h1 className="sr-only">{t.game.screen.title}</h1>
      {isDeadEnd ? (
        <ConnectionScreen why={connection} onAction={actions.tryAgain} />
      ) : following.status === 'not_found' ? (
        <ConnectionScreen
          why={game?.view.type === 'spectator' ? 'watchingEnded' : 'gameNotFound'}
          onAction={actions.tryAgain}
        />
      ) : game ? (
        <Suspense fallback={<Loading connection={connection} />}>
          <WithExpansion type={game.view.public.expansion?.type}>
            <Table {...{ live, game, actions, corner, withChat, loadRules }} />
            <Announcer key={game.game_id} game={game} connection={connection} />
            <FocusKeeper live={live} game={game} />
          </WithExpansion>
        </Suspense>
      ) : (
        <Loading connection={connection} />
      )}
    </div>
  )
}

function Loading({ connection }: Pick<LiveGame, 'connection'>) {
  return (
    <div role="status" className="grid h-full place-content-center gap-1 p-6 text-center">
      <p className="font-display text-2xl">{t.connection.loadingGame}</p>
      {(connection === 'reconnecting' || connection === 'restarting') && (
        <>
          <p className="text-muted-foreground">{t.connection.note[connection]}</p>
          <ConnectNow className="mt-2 justify-self-center" />
        </>
      )}
    </div>
  )
}
