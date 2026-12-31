import { Link, useNavigate } from '@tanstack/react-router'
import { Crest } from '@/components/Crest'
import { Button, buttonVariants } from '@/components/ui/button'
import { Sheet, SheetClose, SheetContent } from '@/components/ui/sheet'
import { AddPerson } from '@/features/friends/AddPerson'
import { GuestUpgrade } from '@/features/friends/GuestUpgrade'
import { PersonDialog } from '@/features/moderation/PersonDialog'
import { partsOf } from '@/features/expansions/registry'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useRematch } from '@/hooks/useRooms'
import { t } from '@/i18n/es'
import { number } from '@/i18n/format'
import type { Game } from '@/lib/socket/machine'

interface GameOverProps {
  game: Game
  names: string[]
  open: boolean
  onOpenChange: (open: boolean) => void
}

/** Final points, with the victory point cards of everyone (O-VIEW-7). I5 REPLACES it. */
export function GameOver({ game, names, open, onOpenChange }: GameOverProps) {
  const text = t.game.screen.over
  const { players, phase, expansion } = game.view.public
  const resultOf = expansion && partsOf(expansion).resultOf
  const own = game.view.type === 'seat' ? game.view.seat : null
  const isWon = phase.type === 'finished' && game.outcome?.ending !== 'stopped'
  const { data: user } = useCurrentUser()
  const canPlayAgain = canRematch(game)
  const rows = isWon
    ? phase.results
    : players.map(({ seat, public_points }) => ({
        seat,
        points: public_points,
        victory_point_cards: 0,
      }))
  const winner = isWon ? phase.winner : null
  const title =
    winner === null ? text.stopped : winner === own ? text.youWon : text.won(names[winner])

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        title={title}
        description={winner === null ? text.stoppedHint : undefined}
        footer={
          <>
            <SheetClose className={buttonVariants({ variant: 'secondary' })}>
              {text.board}
            </SheetClose>
            <Link
              to="/home"
              className={buttonVariants({ variant: canPlayAgain ? 'secondary' : 'default' })}
            >
              {t.errors.notFound.backHome}
            </Link>
            {canPlayAgain && <PlayAgain game={game} />}
          </>
        }
      >
        <ol className="divide-y divide-line">
          {[...rows]
            .sort((a, b) => b.points - a.points)
            .map(({ seat, points, victory_point_cards }) => {
              const player = game.players[seat]
              const result = resultOf?.(game.view.public, seat)
              const rating = game.outcome?.ratings.find(change => change.seat === seat)
              return (
                <li key={seat} className="flex items-center gap-3 py-3">
                  <Crest colour={players[seat].colour} className="h-10" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-lg font-bold">
                      {seat === own ? text.you(names[seat]) : names[seat]}
                    </p>
                    {victory_point_cards > 0 && (
                      <p className="text-sm text-muted-foreground">
                        {text.pointCards(victory_point_cards)}
                      </p>
                    )}
                    {result && <p className="text-sm text-muted-foreground">{result}</p>}
                    {rating && (
                      <p className="text-sm text-muted-foreground">
                        {text.rating(rating.before, rating.after)}
                      </p>
                    )}
                  </div>
                  {player?.type === 'person' && seat !== own && own !== null && (
                    <AddPerson person={player.player} />
                  )}
                  {player?.type === 'person' && player.player.user_id && (
                    <PersonDialog
                      person={{ id: player.player.user_id, name: names[seat] }}
                      gameId={own === null ? undefined : game.game_id}
                    />
                  )}
                  <span
                    role="img"
                    aria-label={t.design.parts.points(points)}
                    className="font-display text-3xl text-gold-ink"
                  >
                    {number(points)}
                  </span>
                </li>
              )
            })}
        </ol>
        {isWon && (
          <Link
            to="/partida/$gameId/resumen"
            params={{ gameId: game.game_id }}
            className={buttonVariants({ variant: 'link', className: 'w-full' })}
          >
            {t.end.open}
          </Link>
        )}
        {canPlayAgain && game.outcome?.rematch_room_id && (
          <p role="status" className="border-t border-line pt-3">
            {t.end.rematch.open}
          </p>
        )}
        {user?.is_guest && own !== null && (
          <GuestUpgrade text={t.friends.guest.results} className="border-t border-line pt-3" />
        )}
      </SheetContent>
    </Sheet>
  )
}

/** Who had a seat in a private game that ended can play it again. */
export const canRematch = (game: Game) =>
  game.view.type === 'seat' && !game.ranked && game.outcome !== null

/** The same people in a new room: the first to ask opens it, and the others enter it. */
export function PlayAgain({ game, className }: { game: Game; className?: string }) {
  const navigate = useNavigate()
  const rematch = useRematch(game.game_id)
  const open = () =>
    rematch.mutate(undefined, {
      onSuccess: ({ room_id }) =>
        void navigate({ to: '/sala/$roomId', params: { roomId: room_id } }),
    })
  return (
    <Button className={className} loading={rematch.isPending} onClick={open}>
      {t.end.rematch.action}
    </Button>
  )
}
