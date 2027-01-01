/**
 * How a player of a full game thinks: simple, and good enough to finish. It knows only its own view,
 * which the screen shows (./screen.ts proves it), and answers with the move to make by hand.
 */
import type { Advisor } from './advisor'
import type { ExpansionPlay } from './expansion'
import type {
  Move,
  PublicView,
  Resource,
  ResourceCounts,
  Seat,
  SeatView,
} from '../../../src/types/play'
import {
  cards,
  cityPlaces,
  COSTS,
  covers,
  lacking,
  legalPlaces,
  mapCards,
  mapOf,
  NONE,
  pips,
  plus,
  RESOURCES,
  roadPlaces,
  routeLength,
  settlementPlaces,
  sum,
  waysToSettle,
  yieldOf,
} from './board'

/** What the people at the table remember: which things were done, so that each is done once. */
export interface Memory {
  /** Kinds of trade already seen in this game. */
  tried: Set<string>
  /** Offers made in this turn. */
  offers: number
  turn: number
  /** Trade with the other players at all. */
  trades: boolean
  /** Who was asked about which offer already. */
  asked: Set<string>
  /** Kinds of move of the expansion that somebody made. */
  made: Set<string>
}

export const newMemory = (trades: boolean): Memory => ({
  tried: new Set(),
  offers: 0,
  turn: 0,
  trades,
  asked: new Set(),
  made: new Set(),
})

const idOf = (key: string) => Number(key.split('-')[1])
const best = <Item>(items: Item[], value: (item: Item) => number): Item | undefined =>
  items.reduce<{ item?: Item; value: number }>(
    (top, item) => (value(item) > top.value ? { item, value: value(item) } : top),
    { value: -Infinity }
  ).item
const mostOf = (counts: ResourceCounts) => best([...RESOURCES], one => counts[one])!

/** What this player's buildings bring in 36 rolls, by resource. */
function income(game: PublicView, seat: number): ResourceCounts {
  const all = { ...NONE }
  game.buildings.forEach((building, corner) => {
    if (building?.seat !== seat) return
    for (const hex of mapOf(game).corners[corner].hexes) {
      const found = yieldOf(game, hex)
      if (found) all[found.resource] += pips(found.number) * (building.piece === 'city' ? 2 : 1)
    }
  })
  return all
}

/** How good a corner is: what it brings, more for what is missing, and a little for a port. */
function worth(game: PublicView, seat: number, corner: number): number {
  const own = income(game, seat)
  const map = mapOf(game)
  const found = map.corners[corner].hexes.map(hex => yieldOf(game, hex))
  const kinds = new Set(found.map(one => one?.resource))
  const isPort = game.board.ports.some(({ edge }) => map.edges[edge].corners.includes(corner))
  return (
    found.reduce((all, one) => all + (one ? pips(one.number) : 0), 0) +
    [...kinds].filter(one => one && own[one] === 0).length * 2.5 +
    (isPort ? 1 : 0)
  )
}

function bestRoad(view: SeatView): number {
  const { seat, public: game } = view
  const legal = legalPlaces(view, 'road').map(idOf)
  const way = best(
    waysToSettle(game, seat, 3).filter(({ first }) => legal.includes(first)),
    ({ corner, roads }) => worth(game, seat, corner) - 4 * roads
  )
  if (way && game.players[seat].settlements_left > 0) return way.first
  return best(legal, edge => {
    const roads = game.roads.map((owner, at) => (at === edge ? seat : owner))
    return routeLength({ ...game, roads }, seat)
  })!
}

/** What to save for, the best first. */
function goals({ seat, public: game }: SeatView): (keyof typeof COSTS)[] {
  const me = game.players[seat]
  const list: (keyof typeof COSTS)[] = []
  const canSettle = me.settlements_left > 0 && settlementPlaces(game, seat, false).length > 0
  if (canSettle) list.push('settlement')
  if (me.cities_left > 0 && cityPlaces(game, seat).length > 0) list.push('city')
  const isNear = waysToSettle(game, seat, 3).length > 0 && me.settlements_left > 0
  const others = Math.max(...game.players.filter(one => one.seat !== seat).map(r => r.route_length))
  const wantsRoute = game.longest_road !== seat && me.route_length + 3 > others
  const canPave = me.roads_left > 0 && roadPlaces(game, seat).length > 0
  if (canPave && !canSettle && (isNear || wantsRoute)) list.push('road')
  if (game.deck_cards > 0) list.push('development')
  return list
}

/** The goal that lacks the fewest cards. */
const nearest = (view: SeatView) =>
  best(goals(view), goal => -sum(lacking(view.own.resources, COSTS[goal])))

function robberHex({ seat, public: game }: SeatView): number {
  return best(
    mapOf(game).hexes.filter(({ hex }) => hex !== game.robber),
    ({ hex, corners }) => {
      const found = yieldOf(game, hex)
      return corners.reduce((all, corner) => {
        const building = game.buildings[corner]
        if (!building) return all
        if (building.seat === seat) return all - 100
        const owner = game.players[building.seat]
        const harm = pips(found?.number ?? 7) * (building.piece === 'city' ? 2 : 1)
        return all + harm + owner.public_points + (owner.resource_cards > 0 ? 3 : 0)
      }, 0)
    }
  )!.hex
}

/** Gives back the cards of the largest piles that the next goal does not need. */
function discard(view: SeatView, count: number): ResourceCounts {
  const goal = nearest(view)
  const need = goal ? COSTS[goal] : NONE
  const chosen = { ...NONE }
  for (let left = count; left > 0; left--) {
    const rest = plus(view.own.resources, chosen, -1)
    const spare = plus(rest, need, -1)
    const from = RESOURCES.filter(one => rest[one] > 0)
    chosen[best(from, one => spare[one])!] += 1
  }
  return chosen
}

/** A development card worth playing now. */
function cardToPlay(view: SeatView): Move | null {
  const { seat, own, public: game } = view
  const { phase } = game
  if (!('turn' in phase) || phase.turn.development_played) return null
  const { knight, road_building, year_of_plenty, monopoly } = own.development
  const isBlocked = mapOf(game).hexes[game.robber].corners.some(
    at => game.buildings[at]?.seat === seat
  )
  if (knight > 0 && (isBlocked || phase.type === 'main')) return { type: 'play_knight' }
  if (phase.type !== 'main') return null
  const goal = nearest(view)
  const missing = goal ? lacking(own.resources, COSTS[goal]) : NONE
  if (road_building > 0 && game.players[seat].roads_left > 1) return { type: 'play_road_building' }
  if (year_of_plenty > 0) {
    const take = { ...NONE }
    const stock = (one: Resource) => ({ none: 0, one: 1, two_or_more: 2 })[game.supply[one]]
    for (let left = 2; left > 0; left--) {
      const free = RESOURCES.filter(one => take[one] < stock(one))
      if (free.length === 0) return null
      take[best(free, one => missing[one] - take[one])!] += 1
    }
    return { type: 'play_year_of_plenty', cards: take }
  }
  if (monopoly > 0) return { type: 'play_monopoly', resource: mostOf(missing) }
  return null
}

function build(view: SeatView, goal: keyof typeof COSTS): Move {
  const { seat, public: game } = view
  if (goal === 'development') return { type: 'buy_development' }
  if (goal === 'road') return { type: 'build_road', edge: bestRoad(view) }
  const places = goal === 'city' ? cityPlaces(game, seat) : settlementPlaces(game, seat, false)
  const corner = best(places, at => worth(game, seat, at))!
  return { type: goal === 'city' ? 'build_city' : 'build_settlement', corner }
}

/** A trade with the supply that brings the goal nearer. */
function supplyTrade(view: SeatView, goal: keyof typeof COSTS): Move | null {
  const { seat, own, public: game } = view
  const spare = plus(own.resources, COSTS[goal], -1)
  const missing = lacking(own.resources, COSTS[goal])
  const get = best(
    RESOURCES.filter(one => missing[one] > 0 && game.supply[one] !== 'none'),
    one => missing[one]
  )
  if (!get) return null
  for (const give of RESOURCES) {
    const rate = Math.min(...game.players[seat].rates[give]) as 2 | 3 | 4
    if (give !== get && spare[give] >= rate) return { type: 'trade_supply', give, rate, get }
  }
  return null
}

function playMain(view: SeatView, memory: Memory): Move {
  const { seat, own, public: game } = view
  const { phase } = game
  if (phase.type !== 'main') throw new Error('not in the main phase')
  const { offer, proposals } = phase.trade
  const hand = own.resources

  if (offer || proposals.length > 0) {
    for (const { seat: partner, give, get } of proposals)
      if (covers(hand, get)) return { type: 'confirm_trade', seat: partner, give: get, get: give }
    if (offer?.type === 'offer' && covers(hand, offer.give)) {
      const taker = offer.answers.find(({ accepted }) => accepted)
      const { give, get } = offer
      if (taker) return { type: 'confirm_trade', seat: taker.seat, give, get }
    }
    if (offer && !memory.tried.has('cancel')) {
      memory.tried.add('cancel')
      return { type: 'cancel_offer' }
    }
  }
  const card = cardToPlay(view)
  if (card) return card

  const list = goals(view)
  const ready = list.find(goal => covers(hand, COSTS[goal]))
  const near = list.find(goal => sum(lacking(hand, COSTS[goal])) === 1)
  // A development card waits when something better lacks one card, unless a 7 would hurt.
  const waits = ready === 'development' && near && near !== ready && sum(hand) < 8
  if (ready && !waits) return build(view, ready)

  for (const goal of list) {
    const move = supplyTrade(view, goal)
    if (move && sum(lacking(hand, COSTS[goal])) <= 2) return move
  }
  const goal = nearest(view)
  if (memory.trades && goal && memory.offers === 0) {
    const missing = lacking(hand, COSTS[goal])
    const spare = plus(hand, COSTS[goal], -1)
    const give = mostOf(spare)
    const get = mostOf(missing)
    if (spare[give] > 0 && missing[get] > 0) {
      memory.offers += 1
      if (!memory.tried.has('request')) {
        memory.tried.add('request')
        return { type: 'offer_trade', give: NONE, get: cards({ [get]: 1 }) }
      }
      return { type: 'offer_trade', give: cards({ [give]: 1 }), get: cards({ [get]: 1 }) }
    }
  }
  // Too many cards for a 7: change four equal ones for whatever there is least of.
  if (sum(hand) > 7) {
    const least = best(
      RESOURCES.filter(one => game.supply[one] !== 'none'),
      one => -hand[one]
    )
    const most = mostOf(hand)
    const rate = Math.min(...game.players[seat].rates[most]) as 2 | 3 | 4
    if (least && least !== most && hand[most] >= rate + 1)
      return { type: 'trade_supply', give: most, rate, get: least }
  }
  return { type: 'end_turn' }
}

/** What an opponent says to an open offer or request, or null to let it pass. */
function answer(view: SeatView, memory: Memory): Move | null {
  const { seat, own, public: game } = view
  const { phase } = game
  if (phase.type !== 'main' || !phase.trade.offer) return null
  const { offer } = phase.trade
  const { number: turn, active } = phase.turn
  const hand = own.resources
  const mine = phase.trade.proposals.find(open => open.seat === seat)
  if (mine) {
    if (memory.tried.has('withdraw')) return null
    memory.tried.add('withdraw')
    return { type: 'withdraw_proposal' }
  }
  const isLate = game.players[active].public_points >= 8
  const wanted = offer.get
  const goal = nearest(view)
  const need = goal ? COSTS[goal] : NONE
  /** What I would like most and can be asked for: not what I give. */
  const wish = mostOf(mapCards(one => (wanted[one] > 0 ? -99 : need[one] - hand[one])))
  if (offer.type === 'request') {
    if (isLate || !covers(hand, wanted)) return null
    return { type: 'propose_trade', turn, give: wanted, get: cards({ [wish]: 1 }) }
  }
  const { give, get } = offer
  const spares = RESOURCES.every(one => get[one] === 0 || hand[one] - get[one] >= 1)
  if (!isLate && covers(hand, get)) {
    // Once in a game, another price instead of a yes.
    if (!memory.tried.has('counter') && hand[wish] === 0 && give[wish] === 0) {
      memory.tried.add('counter')
      return { type: 'propose_trade', turn, give: get, get: cards({ [wish]: 1 }) }
    }
    if (spares) return { type: 'accept_trade', turn, give, get }
  } else {
    // Who cannot pay says so once in a game, and then lets it pass: O-TRADE-8.
    if (memory.tried.has(`decline ${seat}`)) return null
    memory.tried.add(`decline ${seat}`)
  }
  return { type: 'decline_trade', turn, give, get }
}

/** The move of this player now, or null when they have nothing to say. */
function decide(view: SeatView, memory: Memory): Move | null {
  const { seat, own, public: game } = view
  const { phase } = game
  if ('turn' in phase && phase.turn.number !== memory.turn) {
    memory.turn = phase.turn.number
    memory.offers = 0
  }
  if (!game.must_act.includes(seat)) return answer(view, memory)
  switch (phase.type) {
    case 'expansion':
      throw new Error('with an expansion the engine decides: askEngine')
    case 'first_player':
      return { type: 'roll_first' }
    case 'setup_settlement': {
      const places = settlementPlaces(game, seat, true)
      return { type: 'place_settlement', corner: best(places, at => worth(game, seat, at))! }
    }
    case 'setup_road':
    case 'road_building': {
      return { type: 'place_road', edge: bestRoad(view) }
    }
    case 'roll':
      return cardToPlay(view) ?? { type: 'roll_dice' }
    case 'discard': {
      const count = phase.owed.find(owed => owed.seat === seat)!.count
      return { type: 'discard', cards: discard(view, count) }
    }
    case 'move_robber':
      return { type: 'move_robber', hex: robberHex(view) }
    case 'steal':
      return { type: 'steal', seat: best(phase.targets, one => game.players[one].resource_cards)! }
    case 'main':
      return playMain({ ...view, own }, memory)
    case 'finished':
      return null
  }
}

/**
 * The same with an expansion, or on the large board, where the engine says what is good. Now and then
 * a player tries something that nobody did yet, so that every kind of move is made by hand.
 */
export async function askEngine(
  views: (SeatView | null)[],
  memory: Memory,
  advisor: Advisor,
  play: ExpansionPlay | null
): Promise<{ seat: Seat; move: Move } | null> {
  const here = views.filter(view => view !== null)
  if (here.length === 0) return null
  const { phase, must_act } = here[0].public
  if (phase.type === 'main') {
    const { offer, proposals } = phase.trade
    for (const view of here) {
      const { seat } = view
      if (seat === phase.turn.active || !offer) continue
      const isAnswered =
        proposals.some(one => one.seat === seat) ||
        (offer.type === 'offer' && offer.answers.some(one => one.seat === seat))
      const key = `${phase.turn.number} ${JSON.stringify([offer.give, offer.get])} ${seat}`
      if (isAnswered || memory.asked.has(key)) continue
      memory.asked.add(key)
      const move = await advisor.bot(view)
      if (move) return { seat, move }
    }
  }
  for (const seat of must_act) {
    const view = views[seat]
    if (!view) continue
    const wish = play?.wish(view, await advisor.legal(view), memory.made)
    const move = wish ?? (await advisor.bot(view))
    if (move) return { seat, move }
  }
  return null
}

/**
 * Who does something now, and what, from the view of each seat. Null is a seat that nobody here can
 * play for: a bot has it, or its person has no line. The opponents answer an offer before its author
 * goes on. Null when the game waits for one of those seats.
 */
export function nextMove(
  views: (SeatView | null)[],
  memory: Memory
): { seat: Seat; move: Move } | null {
  const here = views.filter(view => view !== null)
  if (here.length === 0) return null
  const { phase, must_act } = here[0].public
  if (phase.type === 'main') {
    const { offer, proposals } = phase.trade
    const hasYes = offer?.type === 'offer' && offer.answers.some(({ accepted }) => accepted)
    for (const view of here) {
      const { seat } = view
      const proposes = proposals.some(one => one.seat === seat)
      const waits = offer && !hasYes && proposals.length === 0
      const key = `${phase.turn.number} ${JSON.stringify(offer && [offer.give, offer.get])} ${seat} ${proposes}`
      if (seat === phase.turn.active || !(waits || proposes) || memory.asked.has(key)) continue
      memory.asked.add(key)
      const move = decide(view, memory)
      if (move) return { seat, move }
    }
  }
  for (const seat of must_act) {
    const view = views[seat]
    const move = view && decide(view, memory)
    if (move) return { seat, move }
  }
  return null
}
