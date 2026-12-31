import { t } from '@/i18n/es'
import type { Who } from '@/i18n/es/status'
import type {
  CaravanasEvent,
  CaravanasOrder,
  CaravanasSeatCount,
  Gain,
  PublicView,
  Seat,
} from '@/lib/engine/contract'
import type { Told } from '../parts'
import { isRound, tableOf } from './rules'

const text = t.caravanas.event

type WhoIs = (seat: Seat) => Who

const shares = (counts: CaravanasSeatCount[], who: WhoIs) =>
  counts.map(({ seat, count }) => ({ who: who(seat), count }))
const amounts = (gains: Gain[], who: WhoIs) =>
  gains.map(({ seat, cards }) => ({ who: who(seat), amounts: t.game.resources(cards) }))
/** In that scenario the desert is a lake (CF-MILL-5). */
const hasLake = (view?: PublicView) => !!view && tableOf(view, 'river_mills') !== null
const maybe = (seat: Seat | null, who: WhoIs) => (seat === null ? null : who(seat))

/** What happened, in one short text. */
/** Whether this delivery closed the round: what its player joined later does not count for it. */
function closesRound(
  { seat, order, joined }: Extract<CaravanasEvent, { type: 'order_delivered' }>,
  { view, later }: Told
): boolean {
  const wagon = view && tableOf(view, 'workshops')?.wagons[seat]
  if (!view || !wagon || !joined) return false
  const after = (later?.() ?? []).flatMap(event =>
    event.type === 'expansion' &&
    event.event.type === 'caravanas' &&
    event.event.event.type === 'order_delivered' &&
    event.event.event.seat === seat &&
    event.event.event.joined
      ? [event.event.event.order]
      : []
  )
  const then = wagon.joined.filter(pair => !after.some(other => isSamePair(pair, other)))
  return (
    isRound(view, then) &&
    !isRound(
      view,
      then.filter(pair => !isSamePair(pair, order))
    )
  )
}

const isSamePair = (a: CaravanasOrder, b: CaravanasOrder) =>
  (a.origin === b.origin && a.destination === b.destination) ||
  (a.origin === b.destination && a.destination === b.origin)

export function sentence(event: CaravanasEvent, who: WhoIs, told: Told): string {
  switch (event.type) {
    case 'chronicle_drawn':
      return text.chronicle_drawn(
        t.caravanas.chronicle[event.event ?? 'quiet'].name,
        event.shuffled
      )
    case 'cards_granted':
      return text.cards_granted(amounts(event.gains, who))
    case 'robber_banished':
      return text.robber_banished(maybe(event.seat, who), hasLake(told.view))
    case 'gift_taken':
      return text.gift_taken(who(event.seat), event.resource, event.source)
    case 'favours_gained':
      return text.favours_gained(who(event.seat), event.count)
    case 'settlers_road':
      return text.settlers_road
    case 'settlers_settlement':
      return text.settlers_settlement
    case 'fair_moved':
      return text.fair_moved(shares(event.coins, who))
    case 'card_sold':
      return text.card_sold(who(event.seat), event.resource, event.coins)
    case 'card_bought':
      return text.card_bought(who(event.seat), event.resource, event.coins)
    case 'charter_bought':
      return text.charter_bought(who(event.seat), event.coins)
    case 'keeper_changed':
      return text.keeper_changed(who(event.holder))
    case 'bids_opened':
      return text.bids_opened(
        maybe(event.guide, who),
        event.guide === null ? 0 : event.counts[event.guide]
      )
    case 'caravan_led':
      return text.caravan_led(maybe(event.lantern, who))
    case 'caravan_camped':
      return text.caravan_camped(shares(event.lanterns, who))
    case 'raider_landed':
      return text.raider_landed(event.raiders, maybe(event.beacon, who), amounts(event.lost, who))
    case 'raider_driven':
      return text.raider_driven(who(event.seat), event.resource, event.beacon)
    case 'order_loaded':
      return text.order_loaded(who(event.seat), event.order.origin, event.order.destination)
    case 'order_delivered':
      return text.order_delivered(who(event.seat), event.order.origin, event.order.destination, {
        coins: event.coins,
        joined: event.joined,
        closed: closesRound(event, told),
        hosts: event.hosts.map(who),
      })
    case 'wagon_raised':
      return text.wagon_raised(who(event.seat), event.level)
    default:
      return text[event.type](who(event.seat))
  }
}

/** The seat that an event is about. */
export function actor(event: CaravanasEvent): Seat | null {
  if (event.type === 'keeper_changed') return event.holder
  if (event.type === 'bids_opened') return event.guide
  return 'seat' in event ? event.seat : null
}
