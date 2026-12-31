import type { Board, GameEvent, Hex, PublicView, Seat } from '@/lib/engine/contract'
import { partsOf } from '@/features/expansions/registry'
import { letterOf } from '@/features/board/names'
import { t } from '@/i18n/es'
import { whoIs } from './names'

export interface SentenceContext {
  /** By seat, from `seatNames`. */
  names: string[]
  /** The seat of the reader, or null for a spectator. */
  me: Seat | null
  /** With the board, the robber's sentence says where it went. */
  board?: Board
  /** The state after it, or after `later`. */
  view?: PublicView
  /** What happened between it and that state. */
  later?: () => readonly GameEvent[]
}

const placeOf = (board: Board | undefined, hex: Hex) => {
  if (!board) return null
  const content = board.hexes[hex]
  // The robber does not go to sea or into fog (O-EXP-6).
  if (content.type === 'land') return { terrain: content.terrain, disc: content.number }
  if (content.type === 'fair')
    return { terrain: content.type, disc: null, letter: letterOf(board, hex) }
  return content.type === 'desert' ? { terrain: content.type, disc: null } : null
}

/** What happened, in one short Spanish text. For the log and for screen readers. */
export function eventSentence(
  event: GameEvent,
  { names, me, board, view, later }: SentenceContext
): string {
  const say = t.status.event
  const who = (seat: Seat) => whoIs(names, me, seat)
  const whoOrNull = (seat: Seat | null) => (seat === null ? null : who(seat))

  switch (event.type) {
    case 'first_player_rolled':
    case 'dice_rolled':
      return say[event.type](who(event.seat), event.dice)
    case 'first_player_tied':
      return say.first_player_tied(event.seats.map(who))
    case 'turn_started':
      return say.turn_started(who(event.seat), event.number)
    case 'resources_produced': {
      const gains = event.gains.map(({ seat, cards }) => say.received(who(seat), cards))
      const shortages = event.shortages.map(({ resource, supply, receiver }) =>
        say.shortage(resource, supply, whoOrNull(receiver))
      )
      return [...gains, ...shortages].join(' ') || say.nothing_produced
    }
    case 'starting_resources':
    case 'cards_discarded':
    case 'year_of_plenty_taken':
      return say[event.type](who(event.seat), event.cards)
    case 'robber_moved':
      return say.robber_moved(who(event.seat), placeOf(board, event.hex))
    case 'theft_empty':
    case 'theft_hidden':
      return say[event.type](who(event.thief), who(event.victim))
    case 'theft_seen':
      return say.theft_seen(who(event.thief), who(event.victim), event.resource)
    case 'road_built':
      return say.road_built[event.source](who(event.seat))
    case 'settlement_built':
      return say.settlement_built[event.source](who(event.seat))
    case 'development_bought_seen':
      return say.development_bought_seen(who(event.seat), event.card)
    case 'development_played':
      return say.development_played(who(event.seat), event.card)
    case 'monopoly_taken':
      return say.monopoly_taken(
        who(event.seat),
        event.resource,
        event.losses.map(({ seat, count }) => ({ who: who(seat), count }))
      )
    case 'supply_traded':
      return say.supply_traded(who(event.seat), event.give, event.rate, event.get, event.count)
    case 'offer_made':
    case 'proposal_made':
      return say[event.type](who(event.seat), event.give, event.get)
    case 'trade_completed':
      return say.trade_completed(who(event.seat), who(event.partner), event.give, event.get)
    case 'award_changed':
      return say.award_changed(event.award, whoOrNull(event.previous), whoOrNull(event.holder))
    case 'game_finished':
      return say.game_finished(
        who(event.winner),
        event.results.find(({ seat }) => seat === event.winner)?.points ?? 0
      )
    case 'expansion':
    case 'expansion_secret':
      return partsOf(event.event).sentence(event.event, who, { view, later })
    case 'first_player_chosen':
    case 'city_built':
    case 'development_bought_hidden':
    case 'offer_cancelled':
    case 'offer_accepted':
    case 'offer_declined':
    case 'proposal_withdrawn':
      return say[event.type](who(event.seat))
  }
}

/** The player an event is about, for the crest beside it. Null when it is about several. */
export function eventActor(event: GameEvent): Seat | null {
  switch (event.type) {
    case 'first_player_tied':
      return null
    case 'resources_produced':
      return event.gains.length === 1 ? event.gains[0].seat : null
    case 'theft_empty':
    case 'theft_hidden':
    case 'theft_seen':
      return event.thief
    case 'award_changed':
      return event.holder
    case 'game_finished':
      return event.winner
    case 'expansion':
    case 'expansion_secret':
      return partsOf(event.event).actor(event.event)
    default:
      return event.seat
  }
}
