import { Button } from '@/components/ui/button'
import { Crest } from '@/components/Crest'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type {
  LegalMoves,
  MoveEndTurn,
  MoveRollDice,
  MoveRollFirst,
  PublicView,
  Seat,
} from '@/lib/engine/contract'
import type { GamePlayer } from '@/lib/socket/messages'
import { ClockBadge } from './ClockBadge'
import type { ArrivedClocks } from './clocks'
import { whoIs } from './names'
import { turnPrompt } from './turn-prompt'

export type MainMove = MoveRollFirst | MoveRollDice | MoveEndTurn

interface MainActionProps {
  legal: LegalMoves | null
  /** A move is on its way: the button waits. */
  busy?: boolean
  onMove: (move: MainMove) => void
  className?: string
}

/** What the main action does now, if anything. */
export const mainMove = (legal: LegalMoves | null) =>
  legal?.moves.find(
    (move): move is MainMove =>
      move.type === 'roll_first' || move.type === 'roll_dice' || move.type === 'end_turn'
  )

/** The one vermilion button: roll or end the turn. Nothing when neither is legal. */
export function MainAction({ legal, busy = false, onMove, className }: MainActionProps) {
  const move = mainMove(legal)
  if (!move) return null
  return (
    <Button loading={busy} onClick={() => onMove(move)} className={className}>
      {move.type === 'end_turn' ? t.status.turn.end : t.status.turn.roll}
    </Button>
  )
}

interface TurnBarProps {
  view: PublicView
  /** By seat, from `seatNames`. */
  names: string[]
  /** The seat of the reader, or null for a spectator. */
  me: Seat | null
  legal: LegalMoves | null
  players: GamePlayer[]
  clocks: ArrivedClocks
  /** The server stopped the game (`outcome.ending`). */
  stopped?: boolean
  busy?: boolean
  onMove: (move: MainMove) => void
  /** Take the seat back from the bot (`resume_play`). */
  onResume: () => void
  /** Leave the main action out, where the page puts `MainAction` near the thumb. */
  hideAction?: boolean
  /** Little room: one clock, the reader's or else the one that ends last. The text has the names. */
  compact?: boolean
  className?: string
}

/** A bot holds the reader's seat: say so instead of asking for a move. */
function botPrompt(player: GamePlayer | undefined) {
  if (player?.type !== 'person' || player.control.type !== 'bot') return null
  const canResume = player.control.reason !== 'left'
  return { canResume, text: canResume ? t.status.turn.botPlaysForYou : t.status.turn.youLeft }
}

/** The seat whose time ends last: until then the game may wait. */
function lastOf(seats: Seat[], { clocks }: ArrivedClocks): Seat[] {
  const end = (seat: Seat) => {
    const clock = clocks.seats.find(other => other.seat === seat)
    // A paused clock has no end yet.
    return clock?.type === 'running' ? clock.deadline : clock ? Infinity : 0
  }
  return [...seats].sort((a, b) => end(b) - end(a)).slice(0, 1)
}

/**
 * What I must do now, the clock of everyone the game waits for, and the main action.
 * Size: full width, 3.5rem high; on a phone the action goes under the text.
 */
export function TurnBar({
  view,
  names,
  me,
  legal,
  players,
  clocks,
  stopped = false,
  busy = false,
  onMove,
  onResume,
  hideAction = false,
  compact = false,
  className,
}: TurnBarProps) {
  const text = t.status.turn
  const isOver = stopped || view.phase.type === 'finished'
  const bot = isOver ? null : botPrompt(players.find(({ seat }) => seat === me))
  const prompt = stopped
    ? { text: text.stopped, mine: false }
    : (bot ?? turnPrompt({ view, names, me, legal }))
  const isMine = 'mine' in prompt && prompt.mine
  const waitsForMe = me !== null && view.must_act.includes(me)
  const timed = !compact ? view.must_act : waitsForMe ? [me] : lastOf(view.must_act, clocks)
  const isAlone = view.must_act.length === 1

  return (
    <section
      aria-label={text.label}
      className={cn('flex flex-wrap items-center gap-x-4 gap-y-2', className)}
    >
      <div className="min-w-48 flex-1">
        <p className={cn('text-lg text-balance', isMine && 'font-bold')}>{prompt.text}</p>
        {'turn' in view.phase && (
          <p className="text-sm text-muted-foreground">{text.number(view.phase.turn.number)}</p>
        )}
      </div>
      {!isOver && (
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          {timed.map(seat => (
            <span key={seat} className="inline-flex items-center gap-1.5">
              {!isAlone && !compact && <Crest colour={view.players[seat].colour} className="h-6" />}
              <ClockBadge
                seat={seat}
                who={whoIs(names, me, seat)}
                clocks={clocks}
                large={isAlone || seat === me}
              />
            </span>
          ))}
        </div>
      )}
      {bot?.canResume && (
        <Button loading={busy} onClick={onResume} className="max-sm:w-full">
          {text.resume}
        </Button>
      )}
      {!bot && !isOver && !hideAction && (
        <MainAction legal={legal} busy={busy} onMove={onMove} className="max-sm:w-full" />
      )}
    </section>
  )
}
