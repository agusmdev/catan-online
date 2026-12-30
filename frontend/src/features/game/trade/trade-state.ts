/** What the trade panels work out from the view and the log. What is legal comes only from the engine. */
import {
  RESOURCE_VALUES,
  type GameEvent,
  type MoveConfirmTrade,
  type OpenOffer,
  type Resource,
  type ResourceCounts,
  type Seat,
  type TradeProposal,
  type View,
  type ViewPhaseMain,
} from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import type { LoggedMove } from '@/lib/socket/machine'
import { mapResources, NO_RESOURCES, sameResources, totalOf } from '../hand/resources'
import { isPartnerPart } from '../status/partner'

/** A trade as the reader sees it. */
export interface Terms {
  give: ResourceCounts
  receive: ResourceCounts
}

/** The action phase, while players may trade: not in the partner's part of a turn (R-BIG-10). */
export const mainPhase = ({ public: view }: View): ViewPhaseMain | null =>
  view.phase.type === 'main' && !isPartnerPart(view) ? view.phase : null

export const seatOf = (view: View): Seat | null => (view.type === 'seat' ? view.seat : null)

/** The other side of the same trade. */
export const mirrored = ({ give, receive }: Terms): Terms => ({ give: receive, receive: give })

/** An open offer from the side of its author. */
export const termsOf = ({ give, get }: OpenOffer | TradeProposal): Terms => ({
  give,
  receive: get,
})

/** The cards of `cost` that `hand` does not have. */
export const missingFrom = (hand: ResourceCounts, cost: ResourceCounts) =>
  mapResources(resource => Math.max(0, cost[resource] - hand[resource]))

/** The confirmation of exactly the terms on screen, or null: never of what replaced them. */
export function confirmOf(
  legal: LegalLookup | null,
  seat: Seat,
  { give, receive }: Terms
): MoveConfirmTrade | null {
  const move = legal?.confirmTrade.get(seat)
  return move && sameResources(move.give, give) && sameResources(move.get, receive) ? move : null
}

const only = (resource: Resource, count: number) => ({ ...NO_RESOURCES, [resource]: count })

/** Counteroffers worth one tap, all of which the reader can pay. Empty when nothing fits. */
export function quickProposals(offer: OpenOffer, hand: ResourceCounts, most: number): Terms[] {
  const { give: wanted, receive } = mirrored(termsOf(offer))
  const free = RESOURCE_VALUES.filter(resource => !wanted[resource] && !receive[resource])
  const held = free.filter(resource => hand[resource] > 0)
  const canPay = totalOf(missingFrom(hand, wanted)) === 0

  if (offer.type === 'request') {
    if (totalOf(receive) > 0) return held.map(resource => ({ give: only(resource, 1), receive }))
    const give = mapResources(resource => Math.min(wanted[resource], hand[resource]))
    return totalOf(give) > 0 ? free.map(resource => ({ give, receive: only(resource, 1) })) : []
  }
  const more = RESOURCE_VALUES.filter(resource => receive[resource] > 0 && receive[resource] < most)
  const raised = canPay
    ? more.slice(0, 1).map(resource => ({
        give: wanted,
        receive: { ...receive, [resource]: receive[resource] + 1 },
      }))
    : []
  const swapped = held.map(resource => ({
    give: only(resource, Math.min(totalOf(wanted), hand[resource])),
    receive,
  }))
  return [...raised, ...swapped].slice(0, 4)
}

export type Ending =
  | { why: 'done'; seat: Seat; partner: Seat; give: ResourceCounts; get: ResourceCounts }
  | { why: 'withdrawn' | 'moved_on' | 'turn_over' | 'time_over'; seat: Seat }

/** The last time that open offers closed (O-TRADE-7), read from the log. */
export function lastEnding(log: LoggedMove[]): (Ending & { seq: number }) | null {
  let ending: (Ending & { seq: number }) | null = null
  let active: Seat | null = null
  let hasOffer = false
  const proposals = new Set<Seat>()

  const read = (event: GameEvent, seq: number, byTimer: boolean) => {
    switch (event.type) {
      case 'offer_made':
        hasOffer = true
        active = event.seat
        return
      case 'offer_cancelled':
        hasOffer = false
        ending = { why: 'withdrawn', seat: event.seat, seq }
        return
      case 'proposal_made':
        proposals.add(event.seat)
        return
      case 'offer_accepted':
      case 'proposal_withdrawn':
        proposals.delete(event.seat)
        return
      case 'offer_declined':
        return
      case 'trade_completed':
        ending = { ...event, why: 'done', seq }
        break
      default: {
        // Anything else is the active player's, and it closes all that was open.
        const isOver = event.type === 'turn_started'
        if (active !== null && (hasOffer || proposals.size > 0)) {
          const why = !isOver ? 'moved_on' : byTimer ? 'time_over' : 'turn_over'
          ending = { why, seat: active, seq }
        }
        if (isOver) active = event.seat
      }
    }
    hasOffer = false
    proposals.clear()
  }
  for (const { seq, origin, events } of log) {
    for (const event of events) read(event, seq, origin === 'timer')
  }
  return ending
}
