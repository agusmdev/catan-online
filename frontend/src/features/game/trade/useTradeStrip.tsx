import { Crest } from '@/components/Crest'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import type { Move, Seat, View } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import type { LoggedMove } from '@/lib/socket/machine'
import { totalOf } from '../hand/resources'
import { MoveButton } from './MoveButton'
import { AnswerSign, answersOf, hasOpenTrades } from './OpenTrades'
import { TermsLine } from './TermsLine'
import {
  confirmOf,
  lastEnding,
  mainPhase,
  mirrored,
  missingFrom,
  seatOf,
  termsOf,
  type Ending,
} from './trade-state'
import { useRecent } from './useRecent'

const text = t.trade

/** Whether the open offer still waits for this player's first answer. */
export function isAsked(view: View): boolean {
  const phase = mainPhase(view)
  const me = seatOf(view)
  if (!phase?.trade.offer || me === null || phase.turn.active === me) return false
  return answersOf(view).some(
    ({ seat, answer }) => seat === me && (answer === 'thinking' || answer === 'waiting')
  )
}

function endingText(ending: Ending, names: string[], me: Seat | null): string | null {
  const name = names[ending.seat]
  const isMine = ending.seat === me
  switch (ending.why) {
    case 'done':
      if (isMine) return text.ended.doneMine(names[ending.partner], ending.give, ending.get)
      return ending.partner === me
        ? text.ended.doneMine(name, ending.get, ending.give)
        : text.ended.doneTheirs(name, names[ending.partner])
    case 'withdrawn':
      return isMine ? null : text.ended.withdrawn(name)
    case 'moved_on':
      return isMine ? text.ended.movedOnMine : text.ended.movedOn(name)
    case 'turn_over':
      return isMine ? null : text.ended.turnOver(name)
    case 'time_over':
      return isMine ? text.ended.timeOver : text.ended.turnOver(name)
  }
}

interface TradeStripProps {
  view: View
  names: string[]
  legal: LegalLookup | null
  busy: boolean
  log: LoggedMove[]
  onMove: (move: Move) => void
  /** Opens `OpenTrades`. */
  onSee: () => void
}

/**
 * What goes on between players, in one low line that never covers the board: the offer I am asked
 * about, the answers to mine, or why it all closed. A hook and not a component, because it gives
 * null when there is nothing to say and the screen then shows something else.
 */
export function useTradeStrip(props: TradeStripProps): React.ReactNode {
  const { view, names, legal, busy, log, onMove, onSee } = props
  const ending = useRecent(lastEnding(log))
  const phase = mainPhase(view)
  const me = seatOf(view)
  const trade = phase?.trade

  if (!phase || !trade || !hasOpenTrades(view)) {
    const closed = ending && endingText(ending, names, me)
    return closed ? <p className="min-w-0 flex-1 text-sm text-balance">{closed}</p> : null
  }
  const { offer, proposals } = trade
  const { active } = phase.turn
  const { players } = view.public
  const see = (
    <Button size="sm" variant="secondary" className="ml-auto" onClick={onSee}>
      {text.offer.see}
    </Button>
  )

  if (me === active && view.type === 'seat') {
    // With no offer of mine nobody is thinking about one.
    const answers = answersOf(view).filter(({ answer }) => offer || answer === 'proposes')
    const accepted = answers.filter(({ answer }) => answer === 'accepted')
    const proposing = proposals.map(({ seat }) => names[seat])
    const isRefused = answers.every(({ answer }) => answer === 'declined')
    const line =
      accepted.length > 0
        ? text.answers.ready(accepted.map(({ seat }) => names[seat]))
        : proposing.length > 0
          ? text.answers.proposal(proposing)
          : isRefused
            ? text.answers.nobody
            : text.answers.wait
    const only = accepted.length === 1 && proposals.length === 0 ? accepted[0] : null
    const canPay = offer && totalOf(missingFrom(view.own.resources, offer.give)) === 0
    return (
      <>
        <span className="flex shrink-0 gap-1.5">
          {answers.map(({ seat, answer }) => (
            <span key={seat} className="flex items-center">
              <Crest colour={players[seat].colour} className="h-6" />
              <AnswerSign answer={answer} />
            </span>
          ))}
        </span>
        <span className="line-clamp-2 min-w-0 flex-1 text-sm leading-tight font-bold">{line}</span>
        {only && offer && canPay ? (
          <MoveButton
            size="sm"
            variant="secondary"
            aria-label={text.answers.closeWith(names[only.seat])}
            move={confirmOf(legal, only.seat, termsOf(offer))}
            busy={busy}
            onMove={onMove}
          >
            {text.answers.close}
          </MoveButton>
        ) : (
          see
        )}
      </>
    )
  }

  const mine = proposals.find(({ seat }) => seat === me)
  const line = mine
    ? text.proposal.note(names[active])
    : offer && isAsked(view)
      ? null
      : offer
        ? answersOf(view).some(({ seat, answer }) => seat === me && answer === 'accepted')
          ? text.offer.accepted(names[active])
          : me === null
            ? text.offer.seen(names[active])
            : text.offer.declined
        : text.answers.proposal(proposals.map(({ seat }) => names[seat]))
  if (line !== null || !offer || view.type !== 'seat') {
    return (
      <>
        <Crest
          colour={players[mine || offer ? active : proposals[0].seat].colour}
          className="h-6"
        />
        <span className="line-clamp-2 min-w-0 flex-1 text-sm leading-tight">{line}</span>
        {see}
      </>
    )
  }
  const terms = mirrored(termsOf(offer))
  return (
    <>
      <Crest colour={players[active].colour} labelled className="h-6" />
      <span className="sr-only">{text.offer.makes(names[active])}</span>
      <div className="min-w-0 flex-1">
        <TermsLine
          tight
          receiveFirst
          terms={terms}
          missing={missingFrom(view.own.resources, terms.give)}
        />
      </div>
    </>
  )
}
