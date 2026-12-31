/** What each event of Caravanas shows and sounds like, beside its sentence. */
import type { Place } from '@/features/board/geometry'
import type { SoundName } from '@/features/game/sound/files'
import {
  RESOURCE_VALUES,
  type CaravanasEvent,
  type Gain,
  type Resource,
} from '@/lib/engine/contract'
import type { SignName } from './signs'

export const ICON: Record<CaravanasEvent['type'], SignName> = {
  chronicle_drawn: 'chronicle',
  cards_granted: 'hand',
  robber_banished: 'robber',
  gift_taken: 'gift',
  favours_gained: 'favour',
  settlers_road: 'settlers',
  settlers_settlement: 'settlers',
  fair_moved: 'fair',
  card_sold: 'coin',
  card_bought: 'coin',
  charter_bought: 'charter',
  bridge_built: 'bridge',
  mill_built: 'mill',
  keeper_changed: 'bridge',
  bid_placed: 'caravan',
  bids_opened: 'caravan',
  caravan_led: 'caravan',
  caravan_camped: 'lantern',
  raider_landed: 'raider',
  rider_recruited: 'rider',
  rider_rode: 'rider',
  raider_driven: 'rider',
  order_loaded: 'order',
  order_delivered: 'order',
  wagon_drove: 'wagon',
  wagon_raised: 'wagon',
  road_paved: 'wagon',
}

/** A sound says what kind of thing happened, also of a hidden one: every bid sounds alike. */
export function soundOf(event: CaravanasEvent): SoundName | null {
  switch (event.type) {
    case 'chronicle_drawn':
      return 'chronicle'
    case 'robber_banished':
      return 'robber'
    case 'gift_taken':
      return event.source === 'coins' ? 'coins' : event.source === 'favours' ? 'favour' : null
    case 'favours_gained':
      return 'favour'
    case 'settlers_road':
    case 'settlers_settlement':
      return 'settlers'
    case 'fair_moved':
      return event.coins.length > 0 ? 'coins' : null
    case 'card_sold':
    case 'card_bought':
    case 'charter_bought':
      return 'coins'
    case 'bridge_built':
      return 'bridge'
    case 'mill_built':
      return 'mill'
    case 'keeper_changed':
      return 'award'
    case 'bid_placed':
      return 'bid'
    case 'caravan_led':
      return 'caravan'
    case 'caravan_camped':
      return event.lanterns.length > 0 ? 'lantern' : null
    case 'raider_landed':
      return 'raiders'
    case 'rider_recruited':
    case 'rider_rode':
      return 'rider'
    case 'raider_driven':
      return event.beacon ? 'beacon' : null
    case 'wagon_drove':
    case 'wagon_raised':
      return 'wagon'
    case 'order_loaded':
    case 'order_delivered':
      return 'workshop'
    case 'road_paved':
      return 'road'
    default:
      return null
  }
}

export function placeOf(event: CaravanasEvent): (Place & { isNew?: boolean }) | null {
  switch (event.type) {
    case 'bridge_built':
    case 'settlers_road':
      return { at: 'edge', id: event.edge, isNew: true }
    case 'settlers_settlement':
      return { at: 'corner', id: event.corner, isNew: true }
    case 'mill_built':
    case 'caravan_led':
    case 'caravan_camped':
    case 'wagon_drove':
      return { at: 'corner', id: event.corner }
    case 'rider_recruited':
    case 'road_paved':
      return { at: 'edge', id: event.edge }
    case 'rider_rode':
      return { at: 'edge', id: event.target }
    case 'fair_moved':
    case 'raider_landed':
    case 'raider_driven':
    case 'robber_banished':
      return { at: 'hex', id: event.hex }
    default:
      return null
  }
}

type Flying = { seat: number; card: Resource; isLost?: boolean }

const cardsIn = (gains: Gain[], isLost = false): Flying[] =>
  gains.flatMap(({ seat, cards }) =>
    RESOURCE_VALUES.flatMap(card =>
      Array.from({ length: cards[card] ?? 0 }, () => ({ seat, card, isLost }))
    )
  )

export function cardsOf(event: CaravanasEvent): Flying[] {
  switch (event.type) {
    case 'cards_granted':
      return cardsIn(event.gains)
    case 'raider_landed':
      return cardsIn(event.lost, true)
    case 'gift_taken':
    case 'card_bought':
      return [{ seat: event.seat, card: event.resource }]
    case 'card_sold':
      return [{ seat: event.seat, card: event.resource, isLost: true }]
    case 'raider_driven':
      return event.resource ? [{ seat: event.seat, card: event.resource }] : []
    default:
      return []
  }
}

/** Said aloud only when there is time: the opened bids and the camp say what counts. */
const MINOR = new Set<CaravanasEvent['type']>(['bid_placed', 'wagon_drove', 'rider_rode'])
export const isMinor = ({ type }: CaravanasEvent) => MINOR.has(type)
