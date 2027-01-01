import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import type { Move, SeatView } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import { cn } from '@/lib/utils'
import { sameResources, totalOf } from '../hand/resources'
import { MoveButton } from './MoveButton'
import { missingFrom } from '../hand/resources'
import { mainPhase } from './trade-state'

const text = t.trade.offer

interface AnswerButtonsProps {
  view: SeatView
  names: string[]
  legal: LegalLookup
  busy: boolean
  onMove: (move: Move) => void
  /** Propose something else. */
  onOther: () => void
  /** The large ones of the action bar. */
  large?: boolean
}

/** Decline, propose something else, accept: always in this order, the thumb's side last. */
export function AnswerButtons({
  view,
  names,
  legal,
  busy,
  onMove,
  onOther,
  large = false,
}: AnswerButtonsProps) {
  const phase = mainPhase(view)
  const offer = phase?.trade.offer
  if (!phase || !offer) return null
  // Never narrower than its words: what does not fit beside the others goes on in a second row.
  const size = cn('flex-1 px-2', large && 'min-h-14 @min-[40rem]:min-h-13')
  /** The engine's answer may still be about the offer before this one. */
  const current = <Answer extends { turn: number; give: object; get: object }>(
    move: Answer | null
  ) =>
    move &&
    move.turn === phase.turn.number &&
    sameResources(move.give as typeof offer.give, offer.give) &&
    sameResources(move.get as typeof offer.get, offer.get)
      ? move
      : null

  if (offer.type === 'request') {
    return (
      <Button
        className={cn(size, 'w-full')}
        disabled={busy || !legal.proposeTrade}
        onClick={onOther}
      >
        {text.propose}
      </Button>
    )
  }
  const answer = offer.answers.find(({ seat }) => seat === view.seat)
  const missing = missingFrom(view.own.resources, offer.get)
  const reason = answer
    ? answer.accepted
      ? text.accepted(names[phase.turn.active])
      : text.declined
    : totalOf(missing) > 0
      ? text.missing(missing)
      : null
  return (
    <div className="grid w-full grid-cols-1 gap-1.5">
      {reason && !large && <p className="text-sm text-muted-foreground">{reason}</p>}
      <div className="flex flex-wrap gap-2">
        <MoveButton
          variant="secondary"
          className={size}
          move={current(legal.declineTrade)}
          busy={busy}
          onMove={onMove}
        >
          {text.decline}
        </MoveButton>
        <Button
          variant="secondary"
          className={size}
          aria-label={text.otherLabel}
          disabled={busy || !legal.proposeTrade}
          onClick={onOther}
        >
          {text.other}
        </Button>
        {large && totalOf(missing) > 0 ? (
          // The reason in the place of a button that could do nothing.
          <p className={cn(size, 'flex items-center text-sm leading-tight text-balance')}>
            {text.missing(missing)}
          </p>
        ) : (
          <MoveButton
            className={size}
            move={current(legal.acceptTrade)}
            busy={busy}
            onMove={onMove}
          >
            {text.accept}
          </MoveButton>
        )}
      </div>
    </div>
  )
}
