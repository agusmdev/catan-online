/** What is worth saying about each thing that happens, to one reader. Pure: no time, no React. */
import type { GameEvent, ResourceCounts, Seat, View, ViewPhase } from '@/lib/engine/contract'
import type { LoggedMove } from '@/lib/socket/machine'
import { partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import { NO_RESOURCES, totalOf } from '../hand/resources'
import { askedPiece } from '../placing/pieces'
import { isPartnerNumber, isPartnerPart } from '../status/partner'
import { eventActor, eventSentence } from '../status/event-sentence'
import { missingFrom } from '../trade/trade-state'
import { isAsked } from '../trade/useTradeStrip'
import { turnPrompt } from '../status/turn-prompt'

/** 3: about the reader. 2: changes the game. 1: only if there is time. */
type Weight = 1 | 2 | 3

export interface News {
  text: string
  weight: Weight
  /** Newer news about the same thing takes its place. */
  topic?: string
  /** It cannot wait for a pause. */
  urgent?: boolean
  /** The answer to a key that the reader has just pressed, which silenced what was being said. */
  isAnswer?: boolean
  /** Cards from dice: several rolls become one sentence. */
  gains?: ResourceCounts
}

export type Change =
  | { type: 'say'; news: News }
  /** These topics are over: what was not said yet need not be. */
  | { type: 'forget'; topics: string[] }
  /** Says it only if the topic was already said. Otherwise forgets both. */
  | { type: 'close'; topic: string; news: News }

export interface Reader {
  me: Seat | null
  /** By seat, from `seatNames`. */
  names: string[]
  /** The state after the last of the moves. */
  view: View
  /** What happened after the move that is told, until that state. */
  later?: () => readonly GameEvent[]
}

const say = (weight: Weight, text: string, more: Partial<News> = {}): Change => ({
  type: 'say',
  news: { weight, text, ...more },
})
const answerOf = (seat: Seat) => `answer ${seat}`
const TRADES = ['offer', ...[0, 1, 2, 3, 4, 5].map(answerOf)]
const OVER: Change = { type: 'forget', topics: TRADES }

/**
 * Only the events of this seat are the source, as the server redacted them (O-VIEW): nothing here
 * can say more than the player may know.
 */
export function changesOf(move: LoggedMove, reader: Reader): Change[] {
  const { me, view } = reader
  const changes = move.events.flatMap(event => changesOfEvent(event, move, reader))
  const isOwn = me !== null && playedBy(move, view.public.players.length) === me
  if (isOwn && move.origin === 'player') {
    return changes.map(change =>
      change.type === 'say' ? { ...change, news: { ...change.news, isAnswer: true } } : change
    )
  }
  const isTimedOut = isOwn && move.origin === 'timer'
  return isTimedOut ? [say(3, t.aloud.timeOver, { topic: 'time' }), ...changes] : changes
}

/** Whose move it was. The end of a turn has only the event of the next player's. */
function playedBy({ events }: LoggedMove, players: number): Seat | null {
  const [first] = events
  if (!first) return null
  if (first.type === 'turn_started') {
    if (players <= 4) return (first.seat + players - 1) % players
    // The partner sits three seats on, and then the turn passes by one (O-BIG-1).
    const back = isPartnerNumber(players, first.number) ? 3 : -2
    return (first.seat + players - back) % players
  }
  // An expansion may have something to say before the dice, which is about nobody.
  return events.map(eventActor).find(seat => seat !== null) ?? null
}

function changesOfEvent(event: GameEvent, move: LoggedMove, reader: Reader): Change[] {
  const { me, names, view } = reader
  const sentence = () =>
    eventSentence(event, {
      names,
      me,
      board: view.public.board,
      view: view.public,
      later: () => [
        ...move.events.slice(move.events.indexOf(event) + 1),
        ...(reader.later?.() ?? []),
      ],
    })
  const isMine = eventActor(event) === me && me !== null
  const active = 'turn' in view.public.phase ? view.public.phase.turn.active : null

  switch (event.type) {
    case 'turn_started':
      // For the reader the question of the phase says it: see `askOf`.
      return isMine
        ? [OVER]
        : [OVER, say(1, t.aloud.theirTurn(names[event.seat]), { topic: 'turn' })]
    case 'dice_rolled': {
      const [a, b] = event.dice
      const text = isMine ? sentence() : t.aloud.rolled(names[event.seat], a + b)
      return [{ type: 'forget', topics: ['turn'] }, say(isMine ? 3 : 2, text)]
    }
    case 'resources_produced': {
      const own = event.gains.find(({ seat }) => seat === me)
      if (own) {
        const gains = { ...NO_RESOURCES, ...own.cards }
        return [say(3, t.aloud.received(gains), { gains })]
      }
      const isMyRoll = move.events.some(
        other => other.type === 'dice_rolled' && other.seat === me && me !== null
      )
      return isMyRoll ? [say(2, t.aloud.receivedNothing)] : []
    }
    case 'first_player_rolled':
    case 'development_bought_seen':
    case 'development_bought_hidden':
    case 'year_of_plenty_taken':
    case 'supply_traded':
      return [say(isMine ? 3 : 1, sentence())]
    case 'starting_resources':
    case 'cards_discarded':
      return isMine ? [say(3, sentence())] : []
    case 'first_player_tied':
    case 'first_player_chosen':
    case 'robber_moved':
    case 'development_played':
      return [say(2, sentence())]
    case 'road_built':
      return [say(isMine ? 2 : 1, sentence())]
    case 'settlement_built':
      return [say(isMine || event.source === 'purchase' ? 2 : 1, sentence())]
    case 'city_built':
      return [say(2, sentence())]
    case 'expansion': {
      const isMinor = partsOf(event.event).isMinor?.(event.event)
      return [say(isMine ? 3 : isMinor ? 1 : 2, sentence())]
    }
    case 'expansion_secret':
      return [say(isMine ? 3 : 2, sentence())]
    case 'theft_empty':
    case 'theft_hidden':
    case 'theft_seen': {
      const isVictim = event.victim === me && me !== null
      return [say(isMine || isVictim ? 3 : 1, sentence(), { urgent: isVictim })]
    }
    case 'monopoly_taken':
      return [say(isMine || event.losses.some(({ seat }) => seat === me) ? 3 : 2, sentence())]
    case 'offer_made':
      if (isMine || me === null) return [say(isMine ? 2 : 1, sentence(), { topic: 'offer' })]
      return [say(3, offerTo(event, reader), { topic: 'offer' })]
    case 'offer_cancelled':
      if (isMine) return [OVER, say(2, sentence())]
      return [{ type: 'close', topic: 'offer', news: { weight: 2, text: sentence() } }]
    case 'offer_accepted':
    case 'offer_declined': {
      if (isMine) return [{ type: 'forget', topics: ['offer'] }, say(2, sentence())]
      if (me === null || active !== me) return []
      const name = names[event.seat]
      const text = event.type === 'offer_accepted' ? t.aloud.accepted(name) : t.aloud.declined(name)
      return [say(3, text, { topic: answerOf(event.seat) })]
    }
    case 'proposal_made':
      if (isMine) return [say(2, sentence())]
      if (me === null || active !== me) return []
      return [
        say(3, t.aloud.proposal(names[event.seat], event.give, event.get), {
          topic: answerOf(event.seat),
        }),
      ]
    case 'proposal_withdrawn':
      if (isMine) return [say(2, sentence())]
      if (me === null || active !== me) return []
      return [{ type: 'close', topic: answerOf(event.seat), news: { weight: 2, text: sentence() } }]
    case 'trade_completed':
      return [OVER, say(isMine || event.partner === me ? 3 : 1, sentence())]
    case 'award_changed':
      return [say(3, sentence())]
    case 'game_finished':
      return [say(3, sentence(), { urgent: true, topic: 'end' })]
  }
}

function offerTo(
  { seat, give, get }: Extract<GameEvent, { type: 'offer_made' }>,
  { names, view }: Reader
): string {
  if (totalOf(give) === 0) return t.aloud.offerWants(names[seat], get)
  if (totalOf(get) === 0) return t.aloud.offerGives(names[seat], give)
  const text = t.aloud.offer(names[seat], give, get)
  const missing = view.type === 'seat' ? missingFrom(view.own.resources, get) : NO_RESOURCES
  return totalOf(missing) > 0 ? `${text} ${t.trade.offer.missing(missing)}` : text
}

/** An offer to the reader that ended with no event of its own: its author went on. */
export function silentEnding(before: View, reader: Reader): Change | null {
  const { phase } = reader.view.public
  if (!isAsked(before) || phase.type !== 'main' || phase.trade.offer) return null
  const text = t.trade.ended.movedOn(reader.names[phase.turn.active])
  return { type: 'close', topic: 'offer', news: { weight: 2, text } }
}

const isActing = ({ me, view }: Reader) => me !== null && view.public.must_act.includes(me)

/** PlacingBar is on the screen, and reads its question. */
const asksForPiece = (view: View) => view.type === 'seat' && askedPiece(view, null) !== null

const turnOf = (phase: ViewPhase) => ('turn' in phase ? phase.turn.number : null)

/** Changes with each new thing that the rules ask of the reader. */
function askKey(reader: Reader): string {
  const { phase } = reader.view.public
  if (!isActing(reader) || phase.type === 'finished') return ''
  // An action phase follows from the reader's own roll. Only a partner's part begins with one.
  if (phase.type === 'main' && !isPartnerPart(reader.view.public)) return ''
  const when =
    'turn' in phase ? phase.turn.number : 'round' in phase ? JSON.stringify(phase.round) : ''
  // An expansion may ask for several things in one turn. Only what it asks of the reader counts: a
  // rival who has answered the same question is no new one.
  const { names, me, view } = reader
  const what =
    phase.type === 'expansion' ? turnPrompt({ view: view.public, names, me, legal: null }).text : ''
  return `${phase.type} ${phase.type === 'first_player' ? '' : when} ${what}`
}

/**
 * What the rules ask of the reader now, when it is new. It is urgent when the reader was waiting,
 * and not when it follows from their own move.
 */
export function askOf(before: View | null, reader: Reader): Change[] {
  const { me, names, view } = reader
  const key = askKey(reader)
  const last = before ? { ...reader, view: before } : null
  if (key === (last ? askKey(last) : null)) return []
  if (!key) return [{ type: 'forget', topics: ['ask'] }]
  const wasActing = !!last && isActing(last)
  const { phase } = view.public
  const isSameTurn =
    !!last && turnOf(last.view.public.phase) === turnOf(phase) && turnOf(phase) !== null
  // Back from a card that the partner played: they know whose part it is, and what it asked is done.
  if (wasActing && isSameTurn && phase.type === 'main') return [{ type: 'forget', topics: ['ask'] }]
  // It is there already.
  if (wasActing && asksForPiece(last.view) && asksForPiece(view)) return []
  const owed = phase.type === 'discard' ? phase.owed.find(({ seat }) => seat === me) : undefined
  const prompt = owed
    ? t.aloud.discard(owed.count)
    : turnPrompt({ view: view.public, names, me, legal: null }).text
  const begins = phase.type === 'roll' || phase.type === 'setup_settlement' || phase.type === 'main'
  const text = begins ? `${t.aloud.yourTurn} ${prompt}` : prompt
  return [
    say(3, text, { topic: 'ask', urgent: !wasActing || (phase.type === 'main' && !isSameTurn) }),
  ]
}
