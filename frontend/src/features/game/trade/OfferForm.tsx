import { useState } from 'react'
import { ArrowLeftIcon } from 'lucide-react'
import { ResourceChip } from '@/components/ResourceChip'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import type { CardKind, Move, ResourceCounts, SeatView, ViewPhaseMain } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import { useDraft } from '../drafts'
import { kindsOf } from '../hand/kinds'
import {
  countOf,
  isResource,
  kindsIn,
  mapResources,
  missingFrom,
  NO_RESOURCES,
  sameResources,
  totalOf,
} from '../hand/resources'
import { ResourceTiles } from './ResourceTiles'
import { mirrored, quickProposals, termsOf, type Terms } from './trade-state'

const text = t.trade.form

interface OfferFormProps {
  view: SeatView
  phase: ViewPhaseMain
  names: string[]
  legal: LegalLookup
  busy: boolean
  onMove: (move: Move) => void
}

/** What the form starts with: what I have open, or what I was asked for, as far as I can pay. */
function startingTerms({ seat, own }: SeatView, { trade, turn }: ViewPhaseMain): Terms {
  const mine = turn.active === seat ? trade.offer : trade.proposals.find(open => open.seat === seat)
  if (mine) return termsOf(mine)
  if (turn.active === seat || !trade.offer) return { give: NO_RESOURCES, receive: NO_RESOURCES }
  const { give, receive } = mirrored(termsOf(trade.offer))
  return {
    give: mapResources(one => Math.min(countOf(give, one), countOf(own.resources, one))),
    receive,
  }
}

/**
 * Makes an offer as the active player, or a proposal as an opponent. Mount it again for each turn,
 * so that nothing written for one player reaches another. An opponent reads first what they receive,
 * as in the offer they answer. It follows the turn and not the offer, which can go while they write.
 */
export function OfferForm({ view, phase, names, legal, busy, onMove }: OfferFormProps) {
  const [{ give, receive }, setTerms] = useDraft('terms', () => startingTerms(view, phase))
  const [blocked, setBlocked] = useState<string | null>(null)
  const { offer, proposals } = phase.trade
  const { number: turn, active } = phase.turn
  const hand = view.own.resources
  const kinds = kindsOf(view.public)
  const isMine = active === view.seat
  const limits = legal.offerTrade ?? legal.proposeTrade

  /** One resource cannot be on both sides (R-TRADE-5). */
  const limit = (cards: ResourceCounts, other: ResourceCounts) =>
    mapResources(kind => (countOf(other, kind) > 0 ? 0 : countOf(cards, kind)))
  const all = mapResources(
    kind => (isResource(kind) ? limits?.max_each : limits?.max_each_good) ?? 0
  )
  const change = (terms: Terms) => {
    setTerms(terms)
    setBlocked(null)
  }
  const explain = (resource: CardKind, other: ResourceCounts) =>
    setBlocked(countOf(other, resource) > 0 ? text.bothSides(resource) : text.noMore(resource))

  const isFull = totalOf(give) > 0 && totalOf(receive) > 0
  const isEmpty = totalOf(give) === 0 && totalOf(receive) === 0
  const missing = missingFrom(hand, give)
  const open = isMine ? offer : proposals.find(({ seat }) => seat === view.seat)
  const isSame = !!open && sameResources(open.give, give) && sameResources(open.get, receive)
  const canSend = isMine ? !isEmpty : isFull && totalOf(missing) === 0

  const note = ((): string => {
    if (blocked) return blocked
    if (isMine) {
      if (totalOf(missing) > 0) return text.bluff(missing)
      if (isEmpty || isFull) return isFull ? text.toAll : text.hint
      return totalOf(give) > 0 ? text.offering(give) : text.looking(receive)
    }
    return isFull ? text.proposalHint(names[active]) : text.proposalNeeds
  })()

  const propose = (terms: Terms) =>
    onMove({ type: 'propose_trade', turn, give: terms.give, get: terms.receive })
  const quick = !isMine && offer && !open ? quickProposals(offer, hand, all, kinds) : []

  const giving = (
    <ResourceTiles
      kinds={kinds}
      label={t.trade.give}
      value={give}
      max={limit(isMine ? all : (legal.proposeTrade?.cards ?? NO_RESOURCES), receive)}
      held={hand}
      onChange={cards => change({ give: cards, receive })}
      onBlocked={resource => explain(resource, receive)}
    />
  )
  const receiving = (
    <ResourceTiles
      kinds={kinds}
      label={t.trade.receive}
      value={receive}
      max={limit(all, give)}
      onChange={cards => change({ give, receive: cards })}
      onBlocked={resource => explain(resource, give)}
    />
  )

  return (
    <div className="grid gap-4">
      {quick.length > 0 && (
        <section aria-label={text.quick}>
          <h3 className="mb-1 font-bold">{text.quick}</h3>
          <ul className="grid grid-cols-2 gap-2 [@media(max-height:500px)]:sm:grid-cols-4">
            {quick.map(terms => (
              <li key={JSON.stringify(terms)}>
                <Button
                  variant="secondary"
                  className="h-auto min-h-touch w-full gap-1 px-1.5 py-1"
                  aria-label={text.quickNamed(terms.give, terms.receive)}
                  disabled={busy}
                  onClick={() => propose(terms)}
                >
                  <Amounts title={t.trade.receive} cards={terms.receive} />
                  <ArrowLeftIcon aria-hidden className="text-muted-foreground" />
                  <Amounts title={t.trade.give} cards={terms.give} />
                </Button>
              </li>
            ))}
          </ul>
          <p className="mt-4 border-t border-line pt-3 text-muted-foreground">{text.own}</p>
        </section>
      )}
      <div className="grid gap-x-6 gap-y-3 [@media(max-height:500px)]:sm:grid-cols-2">
        {isMine ? giving : receiving}
        {isMine ? receiving : giving}
      </div>
      <div className="sticks-low -mb-4 grid gap-2 bg-background pt-1 pb-4 [@media(max-height:500px)]:sm:grid-cols-2 [@media(max-height:500px)]:sm:items-center [@media(max-height:500px)]:sm:gap-x-6">
        <p role="status" className="min-h-10 text-sm text-pretty text-muted-foreground">
          {note}
        </p>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="ghost"
            disabled={isEmpty}
            onClick={() => change({ give: NO_RESOURCES, receive: NO_RESOURCES })}
          >
            {text.clear}
          </Button>
          <Button
            className="shrink grow basis-36"
            disabled={!canSend || isSame}
            loading={busy}
            onClick={() =>
              isMine
                ? onMove({ type: 'offer_trade', give, get: receive })
                : propose({ give, receive })
            }
          >
            {isMine
              ? open
                ? text.replace
                : text.offer
              : open
                ? text.replaceProposal
                : text.propose}
          </Button>
        </div>
      </div>
    </div>
  )
}

function Amounts({ title, cards }: { title: string; cards: ResourceCounts }) {
  return (
    <span aria-hidden className="grid justify-items-center gap-0.5">
      <span className="text-xs">{title}</span>
      <span className="flex flex-wrap justify-center">
        {kindsIn(cards).map(resource => (
          <ResourceChip
            key={resource}
            resource={resource}
            count={countOf(cards, resource)}
            className="gap-1"
          />
        ))}
      </span>
    </span>
  )
}
