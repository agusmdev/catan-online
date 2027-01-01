/**
 * Judges a game with contracts/rules.md in hand and the four views on the table, which together show
 * every card. It uses nothing of the engine: each answer is worked out again.
 */
import type { GameEvent, PublicView, ResourceCounts, Seat, SeatView } from '../../../src/types/play'
import {
  COSTS,
  countOf,
  covers,
  isOpen,
  kindsOf,
  mapCards,
  mapKinds,
  mapOf,
  NONE,
  plus,
  RESOURCES,
  roadPlaces,
  routeLength,
  sum,
  yieldOf,
  type CardKind,
} from './board'

const DECK = { knight: 14, victory_point: 5, road_building: 2, year_of_plenty: 2, monopoly: 2 }
/** R-BIG-3 */
const LARGE_DECK = { ...DECK, knight: 20, road_building: 3, year_of_plenty: 3, monopoly: 3 }
const CARDS = Object.keys(DECK) as (keyof typeof DECK)[]
/** Five or six, on the large board (R-BIG-1). */
const isLarge = ({ players }: PublicView) => players.length > 4
/** Of each kind of card in the whole game. */
const cardsIn = (game: PublicView, kind: CardKind, house?: HouseRules) =>
  RESOURCES.some(one => one === kind) ? (isLarge(game) ? 24 : 19) : (house?.goods?.(game) ?? 0)
export const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)
export const show = (value: unknown) => JSON.stringify(value)

/** Who has a part of a turn, by its number (R-FIRST-3, R-BIG-8, O-BIG-1). */
export function seatOfTurn({ players: { length } }: PublicView, first: Seat, number: number): Seat {
  if (length < 5) return (first + number - 1) % length
  const owner = first + Math.floor((number - 1) / 2)
  return (owner + (number % 2 === 0 ? 3 : 0)) % length
}
/** Points of a player as only they know them. */
const pointsOf = ({ own }: SeatView) => own.points

/** What one seat has after a move, and what it was told about it. */
export interface Moment {
  view: SeatView
  events: GameEvent[]
}

export type Report = (rule: string, isRight: boolean, what: () => string) => void

/** The hands while one move goes on, event by event. */
export interface Cards {
  hands: ResourceCounts[]
  pay: (seat: Seat, cost: ResourceCounts, rule: string) => void
  take: (seat: Seat, gain: ResourceCounts) => void
  supply: () => ResourceCounts
}

/** What an expansion changes in the rules, worked out again from its document. */
export interface HouseRules {
  /** The cards of each good, in a game that has them. */
  goods?: (game: PublicView) => number
  goal: (game: PublicView) => number
  /** Public points beside those of R-WIN-1. */
  points: (game: PublicView, seat: Seat) => number
  /** Rates that a player has for a kind of card, beside those of the ports. */
  rates: (game: PublicView, seat: Seat, kind: CardKind) => number[]
  /** What a road costs now, or null for the usual price. */
  roadPrice?: (game: PublicView) => ResourceCounts | null
  /** How many cards the next trade with the supply gives. Without it 1. */
  tradeGives?: (game: PublicView, kind: CardKind) => number
  /** Who acts in a phase of the expansion. */
  mustAct: (game: PublicView) => Seat[]
  canPave: (game: PublicView, edge: number) => boolean
  canSettle: (game: PublicView, corner: number) => boolean
  /** Whether the robber may come to this hex. Without it to any. */
  canRob?: (game: PublicView, hex: number) => boolean
  /** Nobody may steal from this player. */
  isSafe: (game: PublicView, seat: Seat) => boolean
  judgeState: (game: PublicView, check: Report) => void
  open: (was: PublicView, cards: Cards, check: Report) => Ledger
}

/** What lies on the table of an expansion during one move. */
export interface Ledger {
  hear: (event: GameEvent) => void
  /** Where the robber is now, and what a building on a hex gives when its number comes. */
  robber: () => number
  gives: (hex: number, seat: Seat, isCity: boolean, corner: number) => number
  /** Whether a theft that is not the robber's is right, or null when it is the robber's. */
  robs?: (victim: Seat) => boolean | null
  close: (is: PublicView, events: GameEvent[]) => void
}

/** What everybody may see of an event that some see better (O-VIEW-5, O-VIEW-6). */
function forEveryone(event: GameEvent): GameEvent {
  if (event.type === 'theft_seen')
    return { type: 'theft_hidden', thief: event.thief, victim: event.victim }
  if (event.type === 'development_bought_seen')
    return { type: 'development_bought_hidden', seat: event.seat }
  return event
}

/** R-LONG-5: who holds the award, after who held it. */
function longestRoad(before: Seat | null, lengths: number[]): Seat | null {
  const most = Math.max(...lengths)
  if (most < 5) return null
  if (before !== null && lengths[before] === most) return before
  const best = lengths.flatMap((length, seat) => (length === most ? [seat] : []))
  return best.length === 1 ? best[0] : null
}

/** R-ARMY-1, R-ARMY-2 */
function largestArmy(before: Seat | null, knights: number[]): Seat | null {
  const most = Math.max(...knights)
  if (most < 3 || (before !== null && knights[before] === most)) return before
  return knights.indexOf(most)
}

/** What a roll gives, by R-PROD-2 to R-PROD-7. */
function production(
  game: PublicView,
  supply: ResourceCounts,
  number: number,
  ledger: Ledger | undefined
) {
  const map = mapOf(game)
  const due = game.players.map(() => ({ ...NONE }))
  const robber = ledger ? ledger.robber() : game.robber
  const gives = (hex: number, seat: Seat, isCity: boolean, corner: number) =>
    ledger ? ledger.gives(hex, seat, isCity, corner) : hex === robber ? 0 : isCity ? 2 : 1
  const hexes = map.hexes.map(({ hex }) => hex).filter(hex => yieldOf(game, hex)?.number === number)
  const paying = new Set<number>()
  for (const hex of hexes) {
    const { resource } = yieldOf(game, hex)!
    // The one of the robber pays only who trails, with the gentle robber.
    if (hex !== robber && ledger?.gives(hex, 0, false, -1) !== 0) paying.add(hex)
    for (const corner of map.hexes[hex].corners) {
      const building = game.buildings[corner]
      // A seat that is no player gets nothing.
      if (!building || !due[building.seat]) continue
      const count = gives(hex, building.seat, building.piece === 'city', corner)
      due[building.seat][resource] += count
      if (count > 0) paying.add(hex)
    }
  }
  const shortages = []
  for (const resource of RESOURCES) {
    const wanted = due.reduce((all, one) => all + one[resource], 0)
    if (wanted <= supply[resource]) continue
    const takers = due.flatMap((one, seat) => (one[resource] > 0 ? [seat] : []))
    const receiver = takers.length === 1 ? takers[0] : null
    for (const seat of takers) due[seat][resource] = seat === receiver ? supply[resource] : 0
    shortages.push({ resource, supply: supply[resource], receiver })
  }
  return { due, hexes: hexes.filter(hex => paying.has(hex)), shortages }
}

const targetsAt = (game: PublicView, hex: number, thief: Seat, house?: HouseRules) =>
  [...new Set(mapOf(game).hexes[hex].corners.map(corner => game.buildings[corner]?.seat))]
    .filter(seat => seat !== undefined && seat !== thief && seat < game.players.length)
    .filter(seat => !house?.isSafe(game, seat!))
    .sort() as Seat[]

/** What must hold at any moment: section 15 of the rules, and what each view counts. */
function judgeState(views: SeatView[], check: Report, house?: HouseRules) {
  const [{ public: game }] = views
  const map = mapOf(game)
  const deck = isLarge(game) ? LARGE_DECK : DECK
  const { phase, players, buildings, roads } = game
  for (const view of views.slice(1))
    check('INV-5', same(view.public, game), () => `seats 0 and ${view.seat} see another table`)

  const supply = supplyOf(views, house)
  for (const resource of kindsOf(house)) {
    const left = countOf(supply, resource)
    const level = left === 0 ? 'none' : left === 1 ? 'one' : 'two_or_more'
    check('INV-1', left >= 0, () => `${left} of ${resource} left in the supply`)
    check(
      'O-VIEW-3',
      (game.supply[resource] ?? 'none') === level,
      () => `${resource}: ${left} left`
    )
  }
  let known = 0
  for (const card of CARDS) {
    const count = views.reduce((all, { own }, seat) => {
      const played = card === 'victory_point' ? 0 : players[seat].played[card]
      return all + own.development[card] + own.development_new[card] + played
    }, 0)
    known += count
    check('INV-8', count <= deck[card], () => `${count} cards ${card}`)
  }
  check(
    'INV-8',
    game.deck_cards === sum(deck) - known,
    () => `${game.deck_cards} left, ${known} known`
  )

  const lengths = players.map(({ seat }) => routeLength(game, seat))
  players.forEach((player, seat) => {
    const { own } = views[seat]
    const mine = buildings.filter(building => building?.seat === seat)
    const cities = mine.filter(building => building?.piece === 'city').length
    const settlements = mine.length - cities
    const paved = roads.filter(owner => owner === seat).length
    const awards = [game.longest_road, game.largest_army].filter(one => one === seat).length
    const open = settlements + 2 * cities + 2 * awards + (house?.points(game, seat) ?? 0)
    const hidden = own.development.victory_point + own.development_new.victory_point
    const who = `seat ${seat}`
    check('R-INFO-1', player.resource_cards === sum(own.resources), () => `cards of ${who}`)
    check(
      'R-INFO-2',
      player.development_cards === sum(own.development) + sum(own.development_new),
      () => `development cards of ${who}`
    )
    check(
      'INV-2',
      same(
        [player.roads_left, player.settlements_left, player.cities_left],
        [15 - paved, 5 - settlements, 4 - cities]
      ),
      () => `pieces left of ${who}`
    )
    check('R-WIN-1', player.public_points === open, () => `${who}: ${player.public_points}/${open}`)
    check('R-WIN-1', own.points === open + hidden, () => `${who}: ${own.points}/${open + hidden}`)
    check(
      'R-LONG-1',
      player.route_length === lengths[seat],
      () => `route of ${who}: ${player.route_length}, not ${lengths[seat]}`
    )
    for (const resource of kindsOf(house)) {
      const rates = new Set([4, ...(house?.rates(game, seat, resource) ?? [])])
      for (const port of game.board.ports) {
        if (!map.edges[port.edge].corners.some(at => buildings[at]?.seat === seat)) continue
        if (port.type === 'any') rates.add(3)
        else if (port.resource === resource) rates.add(2)
      }
      check(
        'R-TRADE-11',
        same([...rates].sort(), [...(player.rates[resource] ?? [])].sort()),
        () => `rates of ${who} for ${resource}: ${player.rates[resource]}`
      )
    }
  })
  buildings.forEach((building, corner) => {
    if (!building) return
    const near = map.corners[corner].neighbours.some(next => buildings[next])
    check('INV-3', !near, () => `two buildings one edge apart at corner ${corner}`)
  })

  const mustAct =
    phase.type === 'finished'
      ? []
      : phase.type === 'first_player'
        ? phase.round.filter(({ dice }) => !dice).map(({ seat }) => seat)
        : phase.type === 'discard'
          ? phase.owed.map(({ seat }) => seat)
          : phase.type === 'expansion'
            ? (house?.mustAct(game) ?? [])
            : ['turn' in phase ? phase.turn.active : phase.active]
  check('O-VIEW-2', same(game.must_act, mustAct), () => `must act: ${game.must_act}, ${mustAct}`)
  const goal = house?.goal(game) ?? 10
  if (phase.type === 'finished') {
    const { winner, turn, results } = phase
    check('R-WIN-2', winner === turn.active, () => `seat ${winner} wins in another turn`)
    check('R-WIN-2', pointsOf(views[winner]) >= goal, () => `${pointsOf(views[winner])} points win`)
    check(
      'R-WIN-6',
      same(
        results.map(({ points }) => points),
        views.map(pointsOf)
      ),
      () => `results ${show(results)}`
    )
  } else if ('turn' in phase) {
    const points = pointsOf(views[phase.turn.active])
    check('R-WIN-2', points < goal, () => `the game goes on with ${points} points`)
  }
  house?.judgeState(game, check)
}

const supplyBeside = (game: PublicView, hands: ResourceCounts[], house?: HouseRules) =>
  mapKinds(
    kind => cardsIn(game, kind, house) - hands.reduce((all, hand) => all + countOf(hand, kind), 0)
  )
const supplyOf = (views: SeatView[], house?: HouseRules) =>
  supplyBeside(
    views[0].public,
    views.map(({ own }) => own.resources),
    house
  )

/** What one move changed, told by its events. */
function judgeMove(
  before: SeatView[],
  after: SeatView[],
  events: GameEvent[],
  check: Report,
  house?: HouseRules
) {
  const [{ public: was }] = before
  const [{ public: is }] = after
  const count = was.players.length
  const hands = before.map(({ own }) => own.resources)
  const pay = (seat: Seat, cost: ResourceCounts, rule: string) => {
    check(rule, covers(hands[seat], cost), () => `seat ${seat} pays ${show(cost)} without cards`)
    hands[seat] = plus(hands[seat], cost, -1)
  }
  const take = (seat: Seat, gain: ResourceCounts) => {
    hands[seat] = plus(hands[seat], gain)
  }
  const supply = () => supplyBeside(was, hands, house)
  const ledger = house?.open(was, { hands, pay, take, supply }, check)
  const canPave = (edge: number) => !house || house.canPave(was, edge)
  const active = 'turn' in was.phase ? was.phase.turn.active : null
  const has = (type: GameEvent['type']) => events.some(event => event.type === type)
  const mine = (seat: Seat, what: string) =>
    check('R-TURN-6', seat === active, () => `seat ${seat} ${what} in the turn of seat ${active}`)

  check('R-BLD-9', same(was.board, is.board), () => 'the board changed')
  for (const event of events) {
    ledger?.hear(event)
    switch (event.type) {
      case 'first_player_chosen':
      case 'first_player_tied': {
        if (was.phase.type !== 'first_player') break
        const last = events.find(one => one.type === 'first_player_rolled')
        const totals = was.phase.round.map(({ seat, dice }) => {
          const own = dice ?? (last?.type === 'first_player_rolled' ? last.dice : [0, 0])
          return { seat, total: own[0] + own[1] }
        })
        const most = Math.max(...totals.map(({ total }) => total))
        const best = totals.filter(({ total }) => total === most).map(({ seat }) => seat)
        const said = event.type === 'first_player_tied' ? event.seats : [event.seat]
        check('R-FIRST-1', same(best, said), () => `${show(totals)} gives ${said}`)
        break
      }
      case 'turn_started': {
        const number = 'turn' in was.phase ? was.phase.turn.number + 1 : 1
        check('R-TURN-1', event.number === number, () => `turn ${event.number}, not ${number}`)
        if (active === null) break
        const first = 'turn' in was.phase ? was.phase.turn.first : active
        const next = seatOfTurn(was, first, number)
        check('R-FIRST-3', event.seat === next, () => `seat ${event.seat} after seat ${active}`)
        check('R-TURN-5', was.phase.type === 'main', () => `the turn ends in ${was.phase.type}`)
        break
      }
      case 'dice_rolled': {
        mine(event.seat, 'rolls')
        const total = event.dice[0] + event.dice[1]
        check('R-PROD-1', (total !== 7) === has('resources_produced'), () => `a ${total}`)
        // A 7 can end a game with an expansion: judgeState says whether it may.
        if (total !== 7 || is.phase.type === 'finished') break
        const owed = hands.flatMap((hand, seat) =>
          sum(hand) > 7 && !house?.isSafe(was, seat)
            ? [{ seat, count: Math.floor(sum(hand) / 2) }]
            : []
        )
        const said = is.phase.type === 'discard' ? is.phase.owed : []
        check('R-SEVEN-1', same(said, owed), () => `owed ${show(said)}, not ${show(owed)}`)
        const next = owed.length > 0 ? 'discard' : 'move_robber'
        check('R-SEVEN-4', is.phase.type === next, () => `${is.phase.type} after a 7`)
        break
      }
      case 'resources_produced': {
        const dice = events.find(one => one.type === 'dice_rolled')
        const total = dice?.type === 'dice_rolled' ? dice.dice[0] + dice.dice[1] : 0
        const right = production(was, supply(), total, ledger)
        const gains = right.due.flatMap((gain, seat) =>
          sum(gain) > 0 ? [{ seat, cards: gain }] : []
        )
        check('R-PROD-3', same(event.gains, gains), () => `${total} gives ${show(event.gains)}`)
        check('R-PROD-2', same(event.hexes, right.hexes), () => `${total}: hexes ${event.hexes}`)
        check('R-PROD-5', same(event.shortages, right.shortages), () => show(event.shortages))
        right.due.forEach((gain, seat) => take(seat, gain))
        break
      }
      case 'starting_resources': {
        // In `fixed` the cards were there from the start, and the first turn only tells them.
        const corner = was.buildings.findIndex((one, at) => !one && is.buildings[at])
        if (corner < 0) {
          check('R-FIX-7', same(event.cards, hands[event.seat]), () => show(event.cards))
          break
        }
        const gain = { ...NONE }
        for (const hex of mapOf(is).corners[corner].hexes) {
          const found = yieldOf(is, hex)
          if (found) gain[found.resource] += 1
        }
        check('R-SET-6', same(event.cards, gain), () => `starts with ${show(event.cards)}`)
        take(event.seat, event.cards)
        break
      }
      case 'cards_discarded': {
        const owed = was.phase.type === 'discard' ? was.phase.owed : []
        const due = owed.find(({ seat }) => seat === event.seat)?.count
        check('R-SEVEN-1', sum(event.cards) === due, () => `seat ${event.seat} owes ${due}`)
        pay(event.seat, event.cards, 'R-SEVEN-3')
        break
      }
      case 'robber_moved': {
        mine(event.seat, 'moves the robber')
        check(
          'R-ROB-2',
          event.origin === was.robber && event.hex !== was.robber && is.robber === event.hex,
          () => `the robber goes from ${event.origin} to ${event.hex}`
        )
        const targets = targetsAt(was, event.hex, event.seat, house)
        const isTheft = has('theft_seen') || has('theft_empty')
        check('R-ROB-3', isTheft === (targets.length === 1), () => `targets: ${targets}`)
        if (targets.length > 1 && is.phase.type !== 'finished')
          check(
            'R-ROB-4',
            is.phase.type === 'steal' && same(is.phase.targets, targets),
            () => `targets: ${targets}, phase ${is.phase.type}`
          )
        break
      }
      case 'theft_empty':
        check('R-ROB-5', sum(hands[event.victim]) === 0, () => `seat ${event.victim} had cards`)
        break
      case 'theft_seen': {
        const card = { ...NONE, [event.resource]: 1 }
        check(
          'R-ROB-3',
          ledger?.robs?.(event.victim) ??
            targetsAt(is, is.robber, event.thief, house).includes(event.victim),
          () => `seat ${event.victim} has nothing on the hex of the robber`
        )
        pay(event.victim, card, 'R-ROB-7')
        take(event.thief, card)
        break
      }
      case 'road_built': {
        const { edge, seat, source } = event
        const isRight =
          was.phase.type === 'setup_road'
            ? was.roads[edge] === null &&
              mapOf(was).edges[edge].corners.includes(was.phase.settlement)
            : roadPlaces(was, seat).includes(edge)
        const rule = source === 'setup' ? 'R-SET-4' : 'R-BLD-4'
        check(rule, isRight && canPave(edge), () => `seat ${seat} builds a road on edge ${edge}`)
        if (source === 'purchase') pay(seat, house?.roadPrice?.(was) ?? COSTS.road, 'R-BLD-1')
        break
      }
      case 'settlement_built': {
        const { corner, seat, source } = event
        const isFree = isOpen(was, corner) && (!house || house.canSettle(was, corner))
        check('R-BLD-6', isFree, () => `corner ${corner} is not open`)
        if (source === 'setup') break
        const joined = mapOf(was).corners[corner].edges.some(edge => was.roads[edge] === seat)
        check('R-BLD-5', joined, () => `corner ${corner} touches no road of seat ${seat}`)
        pay(seat, COSTS.settlement, 'R-BLD-1')
        break
      }
      case 'city_built': {
        const own = { seat: event.seat, piece: 'settlement' }
        check('R-BLD-7', same(was.buildings[event.corner], own), () => `corner ${event.corner}`)
        pay(event.seat, COSTS.city, 'R-BLD-1')
        break
      }
      case 'development_bought_seen': {
        const { seat, card } = event
        pay(seat, COSTS.development, 'R-BLD-1')
        const now = after[seat].own.development_new[card]
        const had = before[seat].own.development_new[card]
        check('R-DEV-4', now === had + 1, () => `${card} is not among the new cards`)
        break
      }
      case 'development_played': {
        const { seat, card } = event
        const played = 'turn' in was.phase && was.phase.turn.development_played
        mine(seat, `plays ${card}`)
        check('R-DEV-3', !played, () => `seat ${seat} plays a second card`)
        check('R-DEV-4', before[seat].own.development[card] > 0, () => `${card} is not playable`)
        break
      }
      case 'year_of_plenty_taken': {
        const left = supplyOf(before, house)
        const due = Math.min(2, sum(mapCards(one => left[one])))
        check('R-DEV-10', sum(event.cards) === due, () => `takes ${show(event.cards)}`)
        take(event.seat, event.cards)
        break
      }
      case 'monopoly_taken': {
        const { seat, resource } = event
        const losses = hands.flatMap((hand, other) =>
          other !== seat && hand[resource] > 0 ? [{ seat: other, count: hand[resource] }] : []
        )
        check('R-DEV-12', same(event.losses, losses), () => `${show(event.losses)}`)
        for (const loss of losses) {
          const lost = { ...NONE, [resource]: loss.count }
          hands[loss.seat] = plus(hands[loss.seat], lost, -1)
          take(seat, lost)
        }
        break
      }
      case 'supply_traded': {
        const { seat, give, rate, get } = event
        mine(seat, 'trades with the supply')
        check('R-TRADE-8', give !== get, () => `${give} for ${get}`)
        check(
          'R-TRADE-11',
          was.players[seat].rates[give]?.includes(rate) ?? false,
          () => `${rate}:1`
        )
        const left = countOf(supplyOf(before, house), get)
        check('R-TRADE-12', left > 0, () => `no ${get} in the supply`)
        const count = house?.tradeGives?.(was, get) ?? 1
        check('R-TRADE-8', (event.count ?? 1) === count, () => `gives ${event.count}, not ${count}`)
        pay(seat, { ...NONE, [give]: rate }, 'R-TRADE-8')
        take(seat, { ...NONE, [get]: count })
        break
      }
      case 'trade_completed': {
        const { seat, partner, give, get } = event
        mine(seat, 'trades')
        const isFair = kindsOf(house).every(
          one => countOf(give, one) === 0 || countOf(get, one) === 0
        )
        check('R-TRADE-5', isFair, () => `${show(give)} for ${show(get)}`)
        check('R-TRADE-4', sum(give) > 0 && sum(get) > 0, () => 'a gift')
        pay(seat, give, 'R-TRADE-2')
        pay(partner, get, 'R-TRADE-2')
        take(seat, get)
        take(partner, give)
      }
    }
  }
  ledger?.close(is, events)
  after.forEach(({ own, seat }) =>
    check('INV-1', same(own.resources, hands[seat]), () => {
      return `seat ${seat} holds ${show(own.resources)}, not ${show(hands[seat])}`
    })
  )

  const isTradeTalk = events.every(({ type }) => /^(offer|proposal)_/.test(type))
  if (is.phase.type === 'main' && !isTradeTalk) {
    const { offer, proposals } = is.phase.trade
    check('O-TRADE-7', !offer && proposals.length === 0, () => 'offers stay open after a move')
  }
  const lengths = is.players.map(({ seat }) => routeLength(is, seat))
  const road = longestRoad(was.longest_road, lengths)
  check('R-LONG-5', is.longest_road === road, () => `${is.longest_road}, not ${road}: ${lengths}`)
  const knights = is.players.map(({ played }) => played.knight)
  const army = largestArmy(was.largest_army, knights)
  check('R-ARMY-2', is.largest_army === army, () => `${is.largest_army}, not ${army}: ${knights}`)
  const awards = events.filter(({ type }) => type === 'award_changed').length
  const changes = Number(road !== was.longest_road) + Number(army !== was.largest_army)
  check('R-LONG-4', awards === changes, () => `${awards} events for ${changes} changes`)

  if (was.phase.type === 'setup_road' && is.phase.type !== 'finished') {
    // R-SET-1, R-SET-2: clockwise, the last one twice, and back.
    const { first, round, active: placed } = was.phase
    const step = (placed - first + count) % count
    const next =
      round === 1
        ? { round: step === count - 1 ? 2 : 1, seat: step === count - 1 ? placed : placed + 1 }
        : { round: step === 0 ? 3 : 2, seat: step === 0 ? placed : placed - 1 + count }
    const now =
      is.phase.type === 'setup_settlement'
        ? { round: is.phase.round, seat: is.phase.active }
        : { round: 3, seat: 'turn' in is.phase ? is.phase.turn.active : -1 }
    const right = { ...next, seat: next.seat % count }
    check('R-SET-2', same(now, right), () => `${show(now)}, not ${show(right)}`)
  }
}

/** The rules that a move broke, with what happened. `before` is null when it is not known. */
export function judge(before: Moment[] | null, after: Moment[], house?: HouseRules): string[] {
  const faults: string[] = []
  const check: Report = (rule, isRight, what) => {
    if (!isRight) faults.push(`${rule}: ${what()}`)
  }
  const views = after.map(({ view }) => view)
  judgeState(views, check, house)
  const told = after.map(({ events }) => events.map(forEveryone))
  told.forEach((events, seat) =>
    check('O-VIEW-4', same(events, told[0]), () => `seat ${seat} is told ${show(events)}`)
  )
  if (!before) return faults
  // The version of who knows most.
  const events = after[0].events.map(
    (_, index) =>
      after.map(one => one.events[index]).find(one => one && !same(one, forEveryone(one))) ??
      after[0].events[index]
  )
  judgeMove(
    before.map(({ view }) => view),
    views,
    events,
    check,
    house
  )
  return faults
}
