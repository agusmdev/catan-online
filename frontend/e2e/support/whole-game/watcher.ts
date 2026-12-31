/**
 * Listens to what one page receives, as its developer tools would show it. It changes nothing. It
 * keeps the player's own view and log, to compare the screen with, and reports everything that this
 * player should not have been told (R-INFO, O-VIEW).
 */
import type { Page } from '../../fixtures'
import type {
  Clocks,
  GameEvent,
  GamePlayer,
  Move,
  MoveOrigin,
  SeatView,
  ServerMessage,
  ViewPhase,
} from '../../../src/types/play'
import type { ExpansionPlay } from './expansion'
import type { Moment } from './referee'

/** The page keeps so many moves (LOG_LENGTH of lib/socket/machine.ts). Long games have more. */
const LOG_LENGTH = 400
const TURN = ['number', 'first', 'active', 'development_played']
const PHASE: Record<ViewPhase['type'], string[]> = {
  first_player: ['round'],
  setup_settlement: ['first', 'round', 'active'],
  setup_road: ['first', 'round', 'active', 'settlement'],
  roll: ['turn'],
  discard: ['turn', 'dice', 'owed'],
  move_robber: ['turn', 'cause', 'resume'],
  steal: ['turn', 'resume', 'targets'],
  main: ['turn', 'dice', 'trade'],
  road_building: ['turn', 'remaining', 'resume'],
  expansion: ['turn', 'phase'],
  finished: ['turn', 'winner', 'results'],
}
const EVENT: Record<GameEvent['type'], string[]> = {
  first_player_rolled: ['seat', 'dice'],
  first_player_tied: ['seats'],
  first_player_chosen: ['seat'],
  turn_started: ['seat', 'number'],
  dice_rolled: ['seat', 'dice'],
  resources_produced: ['hexes', 'gains', 'shortages'],
  starting_resources: ['seat', 'cards'],
  cards_discarded: ['seat', 'cards'],
  robber_moved: ['seat', 'origin', 'hex'],
  theft_empty: ['thief', 'victim'],
  theft_hidden: ['thief', 'victim'],
  theft_seen: ['thief', 'victim', 'resource'],
  road_built: ['seat', 'edge', 'source'],
  settlement_built: ['seat', 'corner', 'source'],
  city_built: ['seat', 'corner'],
  development_bought_hidden: ['seat'],
  development_bought_seen: ['seat', 'card'],
  development_played: ['seat', 'card'],
  year_of_plenty_taken: ['seat', 'cards'],
  monopoly_taken: ['seat', 'resource', 'losses'],
  supply_traded: ['seat', 'give', 'rate', 'get'],
  offer_made: ['seat', 'give', 'get'],
  offer_cancelled: ['seat'],
  offer_accepted: ['seat'],
  offer_declined: ['seat'],
  proposal_made: ['seat', 'give', 'get'],
  proposal_withdrawn: ['seat'],
  trade_completed: ['seat', 'partner', 'give', 'get'],
  award_changed: ['award', 'previous', 'holder'],
  expansion: ['event'],
  expansion_secret: ['event'],
  game_finished: ['winner', 'results'],
}
const PUBLIC = [
  'rules_version',
  'mode',
  'board',
  'robber',
  'buildings',
  'roads',
  'players',
  'supply',
  'deck_cards',
  'longest_road',
  'largest_army',
  'phase',
  'must_act',
]
const PLAYER = [
  'seat',
  'colour',
  'resource_cards',
  'development_cards',
  'played',
  'roads_left',
  'settlements_left',
  'cities_left',
  'route_length',
  'public_points',
  'rates',
]
const COUNTS = 'wood brick wool wheat ore'.split(' ')
/** Names that only the state of the server has, in any answer over HTTP. */
const SECRET = /"(deck|entropy|supply|resources|development|development_new|own|state)"\s*:/

/** Every key that is not in the contract, and every event meant for somebody else. */
function leaksIn(message: ServerMessage, play: ExpansionPlay | null): string[] {
  const leaks: string[] = []
  const only = (value: object, keys: string[], where: string) => {
    for (const key of Object.keys(value))
      if (!keys.includes(key)) leaks.push(`${where} has the unknown key ${key}`)
  }
  const events = (list: GameEvent[], seat: number) => {
    for (const event of list) {
      only(event, ['type', ...EVENT[event.type]], event.type)
      if (event.type === 'theft_seen' && event.thief !== seat && event.victim !== seat)
        leaks.push(`seat ${seat} learns the card stolen from seat ${event.victim}`)
      if (event.type === 'development_bought_seen' && event.seat !== seat)
        leaks.push(`seat ${seat} learns the card that seat ${event.seat} bought`)
    }
  }
  if (message.type === 'spectator_snapshot' || message.type === 'spectator_update')
    leaks.push(`a player got ${message.type}`)
  if (message.type !== 'seat_snapshot' && message.type !== 'seat_update') return leaks

  const { view } = message
  const game = view.public
  const shared = ['type', 'game_id', 'seq', 'view', 'clocks']
  if (message.type === 'seat_update') {
    only(message, [...shared, 'origin', 'events'], message.type)
    events(message.events, view.seat)
  } else {
    only(message, [...shared, 'ranked', 'players', 'recent', 'outcome'], message.type)
    for (const move of message.recent) {
      only(move, ['seq', 'origin', 'events'], 'recent')
      events(move.events, view.seat)
    }
  }
  only(view, ['type', 'seat', 'own', 'public'], 'view')
  only(view.own, ['resources', 'development', 'development_new', 'points'], 'own')
  only(game, play ? [...PUBLIC, 'expansion'] : PUBLIC, 'public')
  if (play) leaks.push(...play.leaks(game))
  only(game.phase, ['type', ...PHASE[game.phase.type]], game.phase.type)
  if ('turn' in game.phase) only(game.phase.turn, TURN, 'turn')
  for (const player of game.players) only(player, PLAYER, `player ${player.seat}`)
  only(game.supply, COUNTS, 'supply')
  for (const level of Object.values(game.supply))
    if (!['none', 'one', 'two_or_more'].includes(level))
      leaks.push(`the supply tells an exact number: ${level}`)
  return leaks
}

/** What a browser writes by itself when a line is lost. The page cannot keep it from doing so. */
const LOST_LINE = /WebSocket connection to|Failed to load resource|net::ERR_/

export interface SentMove {
  id: string
  move: Move
  /** The final refusal of the server. */
  rejected: string | null
  /** Its page was reloaded or closed since, so nobody is left to send it again. */
  isOrphan: boolean
}

export class Watcher {
  view: SeatView | null = null
  seq = 0
  /** What the log on the screen must say, oldest first. */
  log: { seq: number; origin: MoveOrigin; events: GameEvent[] }[] = []
  /** Who sits where, and who plays for them. */
  players: GamePlayer[] = []
  /** The clocks as they came last, with the moment of their arrival here. */
  clocks: { message: Clocks; at: number } | null = null
  /** What each move left, to compare with the stored game. */
  readonly moments = new Map<number, Moment>()
  /** The moves this page sent, in order, with their ids. */
  readonly sent: SentMove[] = []
  /** Refusals that nobody has looked at yet. */
  readonly rejected: string[] = []
  /** How many snapshots came: one for each time that the page began to follow the game. */
  snapshots = 0
  isOver = false
  /** Taken by the table after each move. */
  private found: string[] = []

  constructor(
    private readonly page: Page,
    backendUrl: string,
    /** The line of this page is bad now, or the server is down. */
    private readonly isLineBad: () => boolean,
    private readonly play: ExpansionPlay | null = null
  ) {
    page.on('domcontentloaded', () => (this.log = []))
    page.on('websocket', socket => {
      socket.on('framereceived', ({ payload }) =>
        this.receive(JSON.parse(String(payload)) as ServerMessage)
      )
      socket.on('framesent', ({ payload }) => {
        const message = JSON.parse(String(payload)) as { type: string }
        if (message.type !== 'move') return
        const { client_move_id: id, move } = message as { client_move_id: string; move: Move } & {
          type: string
        }
        if (!this.sent.some(one => one.id === id))
          this.sent.push({ id, move, rejected: null, isOrphan: false })
      })
    })
    page.on('response', async response => {
      if (response.status() >= 500 && !this.isLineBad())
        this.found.push(`${response.url()} answers ${response.status()}`)
      if (!response.url().startsWith(backendUrl)) return
      const body = await response.text().catch(() => '')
      const secret = SECRET.exec(body)
      if (secret) this.found.push(`${response.url()} answers with ${secret[0]}`)
    })
    page.on('pageerror', error => this.found.push(`error in the page: ${error.message}`))
    page.on('console', message => {
      if (message.type() !== 'error') return
      if (this.isLineBad() && LOST_LINE.test(message.text())) return
      this.found.push(`console: ${message.text().slice(0, 300)}`)
    })
  }

  /** The page goes away: what it has not sent for good is lost with it. */
  leave() {
    for (const move of this.sent) move.isOrphan = true
  }

  /** What went wrong since the last call. */
  takeFaults(): string[] {
    return this.found.splice(0)
  }

  /** The view on the screen. */
  get now(): SeatView {
    if (!this.view) throw new Error(`${this.page.url()} got no view yet`)
    return this.view
  }

  private receive(message: ServerMessage) {
    this.found.push(...leaksIn(message, this.play).map(leak => `HIDDEN INFORMATION: ${leak}`))
    switch (message.type) {
      case 'seat_snapshot': {
        const { seq, view, recent, players, clocks } = message
        this.snapshots++
        this.players = players
        this.clocks = { message: clocks, at: performance.now() }
        const from = recent[0]?.seq ?? seq + 1
        this.log = [...this.log.filter(move => move.seq < from), ...recent].slice(-LOG_LENGTH)
        this.show(seq, view)
        const last = recent.at(-1)
        if (last?.seq === seq) this.moments.set(seq, { events: last.events, view })
        break
      }
      case 'seat_update': {
        const { seq, view, origin, events } = message
        // WS-SEQ-1: an old one is ignored, and after a gap the page asks for a snapshot.
        if (seq !== this.seq + 1) return
        this.log = [...this.log, { seq, origin, events }].slice(-LOG_LENGTH)
        this.moments.set(seq, { view, events })
        this.clocks = { message: message.clocks, at: performance.now() }
        this.show(seq, view)
        break
      }
      case 'game_over':
        this.isOver = true
        break
      case 'game_status':
        this.players = message.players
        this.clocks = { message: message.clocks, at: performance.now() }
        break
      case 'move_rejected': {
        const { rejection, client_move_id: id } = message
        // WS-MOVE-8: these two are not final, and the page sends the move again.
        const text = JSON.stringify(rejection)
        if (/rate_limited|server_error/.test(text)) break
        const move = this.sent.find(one => one.id === id)
        if (move) move.rejected = text
        this.rejected.push(text)
        break
      }
      case 'error':
        // WS-AUTH-2: so the server answers a second `hello`, and a bad line can send it twice.
        if (this.isLineBad() && message.code === 'invalid_message' && message.about === null) break
        this.found.push(`the server answers ${message.code} about ${message.about}`)
    }
  }

  private show(seq: number, view: SeatView) {
    this.seq = seq
    this.view = view
  }
}
