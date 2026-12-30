import { CheckIcon, EllipsisIcon, MessageCircleIcon, XIcon } from 'lucide-react'
import { Crest } from '@/components/Crest'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import type { Move, PublicPlayer, ResourceCounts, Seat, View } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import { cn } from '@/lib/utils'
import { totalOf } from '../hand/resources'
import { AnswerButtons } from './AnswerButtons'
import { MoveButton } from './MoveButton'
import { TermsLine } from './TermsLine'
import {
  confirmOf,
  mainPhase,
  mirrored,
  missingFrom,
  seatOf,
  termsOf,
  type Terms,
} from './trade-state'

const text = t.trade

export type Answer = 'accepted' | 'declined' | 'proposes' | 'thinking' | 'waiting'

const ANSWER_ICON = {
  accepted: CheckIcon,
  declined: XIcon,
  proposes: MessageCircleIcon,
  thinking: EllipsisIcon,
  waiting: EllipsisIcon,
} as const

export function AnswerSign({ answer, className }: { answer: Answer; className?: string }) {
  const Icon = ANSWER_ICON[answer]
  return (
    <Icon
      aria-hidden
      strokeWidth={2.5}
      className={cn(
        'size-4.5 shrink-0',
        answer === 'accepted' && 'text-success',
        answer === 'declined' && 'text-link',
        answer === 'proposes' && 'text-info',
        (answer === 'thinking' || answer === 'waiting') && 'text-muted-foreground',
        className
      )}
    />
  )
}

/** What each opponent of the active player says about what is open. */
export function answersOf(view: View): { seat: Seat; answer: Answer }[] {
  const phase = mainPhase(view)
  if (!phase) return []
  const { offer, proposals } = phase.trade
  return view.public.players
    .filter(({ seat }) => seat !== phase.turn.active)
    .map(({ seat }) => {
      if (proposals.some(open => open.seat === seat)) return { seat, answer: 'proposes' }
      if (offer?.type !== 'offer') return { seat, answer: 'waiting' }
      const given = offer.answers.find(open => open.seat === seat)
      return {
        seat,
        answer: given ? (given.accepted ? 'accepted' : 'declined') : 'thinking',
      }
    })
}

/** Whether anything is open between players. */
export function hasOpenTrades(view: View): boolean {
  const trade = mainPhase(view)?.trade
  return !!trade && (trade.offer !== null || trade.proposals.length > 0)
}

interface OpenTradesProps {
  view: View
  /** By seat, from `seatNames`. */
  names: string[]
  /** Null for a spectator, and while a bot holds my seat. */
  legal: LegalLookup | null
  busy: boolean
  onMove: (move: Move) => void
  /** Opens `TradePanel`: to change my offer, or to propose something else. */
  onEdit: () => void
}

/**
 * All that is open between players, with every answer. Terms are open to the whole table
 * (R-TRADE-7), so spectators see the same without buttons. Size: from 15rem wide.
 */
export function OpenTrades(props: OpenTradesProps) {
  const { view, names, legal, busy, onMove, onEdit } = props
  const phase = mainPhase(view)
  const me = seatOf(view)
  if (!phase || !hasOpenTrades(view)) {
    return <p className="text-muted-foreground">{text.offer.none}</p>
  }
  const { offer, proposals } = phase.trade
  const { active } = phase.turn
  const { players } = view.public
  const isMine = me === active
  const hand = view.type === 'seat' ? view.own.resources : null
  const rows = answersOf(view).filter(({ answer }) => offer || answer === 'proposes')
  const offered = offer && (isMine || me === null ? termsOf(offer) : mirrored(termsOf(offer)))

  return (
    <div className="grid gap-4">
      {offer && offered && (
        <article aria-label={isMine ? text.offer.yours : text.offer.seen(names[active])}>
          <Heading player={players[active]}>
            {isMine ? text.offer.yours : text.offer.seen(names[active])}
          </Heading>
          <TermsLine
            className="mt-1.5"
            terms={offered}
            name={me === null ? names[active] : undefined}
            receiveFirst={me !== null && !isMine}
            missing={hand && !isMine ? missingFrom(hand, offered.give) : undefined}
          />
          {isMine ? (
            <div className="mt-2 flex gap-2 *:flex-1">
              <Button variant="ghost" disabled={busy || !legal?.offerTrade} onClick={onEdit}>
                {text.offer.edit}
              </Button>
              <Button
                variant="outline"
                disabled={busy || !legal?.canCancelOffer}
                onClick={() => onMove({ type: 'cancel_offer' })}
              >
                {text.offer.withdraw}
              </Button>
            </div>
          ) : (
            view.type === 'seat' &&
            legal && (
              <div className="mt-2">
                <AnswerButtons {...{ view, names, legal, busy, onMove }} onOther={onEdit} />
              </div>
            )
          )}
        </article>
      )}
      <ul aria-label={text.answers.label} className="divide-y divide-line border-t border-line">
        {rows.map(({ seat, answer }) => {
          const proposal = proposals.find(open => open.seat === seat)
          // Mine as they stand for me. Those of others, from the side of who proposes.
          const terms = proposal && (isMine ? mirrored(termsOf(proposal)) : termsOf(proposal))
          const closing = isMine ? (terms ?? (answer === 'accepted' && offered) ?? null) : null
          return (
            <li key={seat} className="grid gap-1.5 py-2.5">
              <div className="flex min-h-9 items-center gap-2">
                <Crest colour={players[seat].colour} className="h-6" />
                <span className="min-w-0 flex-1 truncate font-bold">
                  {seat === me ? text.answers.you : names[seat]}
                </span>
                <span className="flex shrink-0 items-center gap-1 text-sm">
                  <AnswerSign answer={answer} />
                  {text.answers[answer]}
                </span>
              </div>
              {terms && (
                <TermsLine
                  terms={terms}
                  name={isMine || seat === me ? undefined : names[seat]}
                  receiveFirst={isMine || seat === me}
                />
              )}
              {closing && hand && (
                <Closing
                  {...{ legal, busy, onMove, seat, hand }}
                  terms={closing}
                  name={names[seat]}
                />
              )}
              {seat === me && proposal && (
                <div className="flex gap-2 *:flex-1">
                  <Button variant="ghost" disabled={busy || !legal?.proposeTrade} onClick={onEdit}>
                    {text.proposal.edit}
                  </Button>
                  <Button
                    variant="outline"
                    disabled={busy || !legal?.canWithdrawProposal}
                    onClick={() => onMove({ type: 'withdraw_proposal' })}
                  >
                    {text.proposal.withdraw}
                  </Button>
                </div>
              )}
            </li>
          )
        })}
      </ul>
    </div>
  )
}

function Heading({ player, children }: { player: PublicPlayer; children: React.ReactNode }) {
  return (
    <p className="flex items-center gap-2 font-bold">
      <Crest colour={player.colour} className="h-6" />
      <span className="min-w-0 truncate">{children}</span>
    </p>
  )
}

interface ClosingProps {
  legal: LegalLookup | null
  busy: boolean
  onMove: (move: Move) => void
  seat: Seat
  name: string
  hand: ResourceCounts
  terms: Terms
}

/** The one button that makes a trade happen (O-TRADE-5), or why it cannot. */
function Closing({ legal, busy, onMove, seat, name, hand, terms }: ClosingProps) {
  const missing = missingFrom(hand, terms.give)
  if (totalOf(missing) > 0) {
    return <p className="text-sm text-link">{text.answers.cannot(missing)}</p>
  }
  return (
    <MoveButton
      variant="secondary"
      aria-label={text.answers.closeWith(name)}
      move={confirmOf(legal, seat, terms)}
      busy={busy}
      onMove={onMove}
    >
      {text.answers.close}
    </MoveButton>
  )
}
