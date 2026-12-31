/**
 * What each move of the game shows on the 3D table, and when. Nothing here touches the screen, and
 * nothing here knows more than the events that this viewer got.
 */
import type {
  CardKind,
  Award,
  Corner,
  DevelopmentCard,
  Dice,
  Edge,
  Hex,
  PublicView,
  Resource,
  ResourceCounts,
  Seat,
} from '@/lib/engine/contract'
import { RESOURCE_VALUES } from '@/lib/engine/contract'
import { isResource } from '@/features/game/hand/resources'
import { produced, started, type Harvest, type MoveStep } from '@/features/game/motion/scenes'

/** Something outside the island: a player (with a card: that pile of theirs), the bank, the deck. */
export type Anchor =
  | { seat: Seat; card?: Resource }
  | { bank: Resource | 'deck' }
  /** Where the screen shows the dice of the turn. */
  | { lies: 'dice' }

export interface Good extends Harvest {
  seat: Seat
}
export type Built =
  | { piece: 'road'; edge: Edge }
  | { piece: 'settlement'; corner: Corner }
  | { piece: 'city'; corner: Corner }

/** What moves in the scene itself. Times in ms from the start of the move. */
export type Act =
  /** `stays`: the screen shows these dice afterwards, in the place where they fell. */
  | { kind: 'roll'; seat: Seat; dice: Dice; stays: boolean }
  | { kind: 'harvest'; at: number; goods: Good[] }
  /** `own`: it already stands there, as the player's pending piece. */
  | { kind: 'build'; at: number; seat: Seat; own: boolean; built: Built }
  | { kind: 'robber'; from: Hex; to: Hex; own: boolean }
  /** With reduced motion: only a light on the place where something is new. */
  | { kind: 'mark'; at: number; place: { built: Built } | { robber: Hex } }
  /** The road of the new holder answers. */
  | { kind: 'route'; at: number; seat: Seat }
  | { kind: 'victory'; winner: Seat }

/** What goes over the panels too, as HTML. */
export type Paper =
  | { kind: 'sum'; at: number; seat: Seat; dice: Dice; stays: boolean }
  /** `card` is null when this viewer may not know it. `side` bends the way, so rows pass by. */
  | { kind: 'card'; at: number; card: Resource | null; from: Anchor; to: Anchor; side: number }
  | { kind: 'played'; at: number; card: DevelopmentCard; from: Anchor }
  | { kind: 'gain'; at: number; seat: Seat; cards: Partial<ResourceCounts> }
  | { kind: 'award'; at: number; award: Award; from: Seat | null; to: Seat | null }
  | { kind: 'victory'; winner: Seat }

export const TIME = {
  /** The dice lie still by now, and are read. */
  diceRest: 850,
  /** From here on the dice of the screen lie in the place of the thrown ones. */
  diceSwap: 180,
  diceLeave: 1650,
  diceGone: 1950,
  /** One good: it comes out of the land, waits a moment and goes. */
  rise: 300,
  hang: 90,
  fly: 560,
  /** Between two of a row, and at most for the whole row. */
  row: 60,
  longestRow: 420,
  card: 620,
  cardRow: 75,
  /** The played card is read before its cards move. */
  played: 1300,
  afterPlayed: 620,
  gain: 1100,
  /** The last plank, the walls: a new piece stands. */
  built: { road: 620, settlement: 520, city: 810, own: 130 },
  award: 1250,
  victory: 6200,
}
/** A card lies in its new place, after its start. */
const CARD_THERE = TIME.card * 0.88
/** More cards than this of one kind on one way look the same. */
const MOST_CARDS = 4

/** When each of a row starts: closer together when there are many. */
export const inRow = (index: number, count: number, gap: number, longest: number) =>
  index * Math.min(gap, longest / Math.max(1, count - 1))

/** How long they walk: a far place is not much later than a near one. */
export const walkTime = (length: number) => 380 + 260 * Math.sqrt(length)

const cardsOf = (cards: Partial<ResourceCounts>) =>
  RESOURCE_VALUES.flatMap(card =>
    Array.from({ length: Math.min(MOST_CARDS, cards[card] ?? 0) }, () => card)
  )

/** Everything that a move shows, for the person in seat `me`, or for a spectator. */
export function storyOf({ events, origin, view }: MoveStep, me: Seat | null) {
  const table: PublicView = view.public
  const acts: Act[] = []
  const papers: Paper[] = []
  const isEnd = events.some(({ type }) => type === 'game_finished')
  let built: Corner | undefined
  /** What comes next waits until this moment. */
  let at = 0
  /** The new piece stands: before that it cannot have won an award. */
  let standing = 0

  /** From when on a viewer understands the move, while the rest of it still plays. */
  let told = 0
  const tellBy = (ms: number) => (told = Math.max(told, ms))

  const isOwn = (seat: Seat) => seat === me && origin === 'player'
  const deal = (cards: Resource[], from: Seat | null, to: Seat | null, side: number, wait = 0) => {
    cards.forEach((card, index) =>
      papers.push({
        kind: 'card',
        at: at + wait + inRow(index, cards.length, TIME.cardRow, TIME.longestRow),
        card,
        from: from === null ? { bank: card } : { seat: from, card },
        to: to === null ? { bank: card } : { seat: to, card },
        side,
      })
    )
    const last = inRow(cards.length - 1, cards.length, TIME.cardRow, TIME.longestRow)
    if (cards.length > 0) tellBy(at + wait + last + CARD_THERE)
  }
  const harvest = (goods: Good[]) => {
    if (goods.length === 0) return
    acts.push({ kind: 'harvest', at, goods })
    // With the first of them: who gets many reads it while the others still come.
    const arrive = at + TIME.rise + TIME.hang + TIME.fly * 0.8
    tellBy(arrive)
    for (const seat of new Set(goods.map(good => good.seat))) {
      const cards: Partial<ResourceCounts> = {}
      for (const good of goods) {
        if (good.seat === seat) cards[good.card] = (cards[good.card] ?? 0) + 1
      }
      papers.push({ kind: 'gain', at: arrive, seat, cards })
    }
  }

  for (const event of events) {
    switch (event.type) {
      case 'first_player_rolled':
      case 'dice_rolled': {
        const { seat, dice } = event
        // Of the throws for the first turn the screen keeps only the viewer's own.
        const stays = event.type === 'dice_rolled' || seat === me
        acts.push({ kind: 'roll', seat, dice, stays })
        papers.push({ kind: 'sum', at: TIME.diceRest - 120, seat, dice, stays })
        at = TIME.diceRest
        tellBy(at)
        break
      }
      case 'resources_produced':
        harvest(
          event.gains.flatMap(({ seat, cards }) =>
            produced(table, event.hexes, seat, cards).map(due => ({ ...due, seat }))
          )
        )
        break
      case 'starting_resources': {
        const { seat, cards } = event
        if (built !== undefined) at = 420
        harvest(started(table, seat, cards, built).map(due => ({ ...due, seat })))
        break
      }
      case 'road_built': {
        const { seat, edge } = event
        const own = isOwn(seat)
        acts.push({ kind: 'build', at, seat, own, built: { piece: 'road', edge } })
        standing = at + TIME.built[own ? 'own' : 'road']
        tellBy(standing)
        break
      }
      case 'settlement_built':
      case 'city_built': {
        const { seat, corner } = event
        const piece = event.type === 'city_built' ? 'city' : 'settlement'
        if (piece === 'settlement') built = corner
        const own = isOwn(seat)
        acts.push({ kind: 'build', at, seat, own, built: { piece, corner } })
        standing = at + TIME.built[own ? 'own' : piece]
        tellBy(standing)
        break
      }
      case 'robber_moved': {
        const own = isOwn(event.seat)
        acts.push({ kind: 'robber', from: event.origin, to: event.hex, own })
        at = own ? 260 : 1000
        tellBy(at)
        break
      }
      case 'theft_seen':
      case 'theft_hidden': {
        // Goods have no picture yet: they pass face down.
        const card =
          event.type === 'theft_seen' && isResource(event.resource) ? event.resource : null
        const from: Anchor = { seat: event.victim, card: card ?? undefined }
        const to: Anchor = { seat: event.thief, card: card ?? undefined }
        papers.push({ kind: 'card', at, card, from, to, side: 1 })
        tellBy(at + CARD_THERE)
        break
      }
      case 'cards_discarded':
        deal(cardsOf(event.cards), event.seat, null, 1)
        break
      case 'supply_traded': {
        const { give, rate, get, count = 1 } = event
        const some = (kind: CardKind, length: number) =>
          isResource(kind) ? Array.from({ length }, () => kind) : []
        deal(some(give, rate), event.seat, null, 1)
        deal(some(get, count), null, event.seat, 1, 260)
        break
      }
      case 'trade_completed':
        deal(cardsOf(event.give), event.seat, event.partner, 1)
        deal(cardsOf(event.get), event.partner, event.seat, 1, 110)
        break
      case 'development_bought_seen':
      case 'development_bought_hidden':
        // Its owner reads it in their hand. Nobody sees its face in the air.
        papers.push({
          kind: 'card',
          at,
          card: null,
          from: { bank: 'deck' },
          to: { seat: event.seat },
          side: 1,
        })
        tellBy(at + CARD_THERE)
        break
      case 'development_played':
        papers.push({ kind: 'played', at, card: event.card, from: { seat: event.seat } })
        at += TIME.afterPlayed
        tellBy(at)
        break
      case 'year_of_plenty_taken':
        deal(cardsOf(event.cards), null, event.seat, 1)
        break
      case 'monopoly_taken':
        event.losses.forEach(({ seat, count }, index) =>
          deal(
            Array.from({ length: Math.min(MOST_CARDS, count) }, () => event.resource),
            seat,
            event.seat,
            index % 2 ? -1 : 1,
            index * 90
          )
        )
        break
      case 'award_changed': {
        // The last moment of the game belongs to the winner.
        if (isEnd) break
        const { award, previous, holder } = event
        const start = Math.max(at + 300, standing)
        papers.push({ kind: 'award', at: start, award, from: previous, to: holder })
        tellBy(start + TIME.award * 0.88)
        if (award === 'longest_road' && holder !== null) {
          acts.push({ kind: 'route', at: start, seat: holder })
        }
        break
      }
      case 'game_finished':
        acts.push({ kind: 'victory', winner: event.winner })
        papers.push({ kind: 'victory', winner: event.winner })
        // The name of the winner is there.
        tellBy(TIME.victory * 0.4)
        break
    }
  }
  return { acts, papers, told }
}

/** The same with reduced motion: nothing moves, and a light says where something is new. */
export const quietly = (acts: Act[]): Act[] =>
  acts.flatMap((act): Act[] => {
    if (act.kind === 'build' && !act.own) {
      return [{ kind: 'mark', at: act.at, place: { built: act.built } }]
    }
    if (act.kind === 'robber' && !act.own) {
      return [{ kind: 'mark', at: 0, place: { robber: act.to } }]
    }
    return []
  })
