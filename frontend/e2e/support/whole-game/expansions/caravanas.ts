/**
 * Caravanas y Fronteras for the whole games: how its choice is made in a room, how each of its moves is
 * made by hand, and what the pages must show of it. Its rules are in caravanas-rules.ts.
 */
import { t } from '../../../../src/i18n/es'
import { expect } from '../../../fixtures'
import type { GameEvent, Move, PublicView, Seat, SeatView } from '../../../../src/types/play'
import { mapOf, placeName, RESOURCES, sum } from '../board'
import type { Choice, ExpansionPlay, ExpansionScreen, Fact } from '../expansion'
import { inBar, named, openShop, placeAt, press, send, type Hands } from '../hands'
import {
  bridgesOf,
  caravanasRules,
  CHARTERS,
  isRound,
  lanternsForPoint,
  partOf,
  payOf,
  phaseOf,
  portsOf,
  ringOf,
  riverOf,
  SETTLERS,
  tableOf,
  workshopsOf,
  type CaravanasEvent,
  type Order,
  type Scenario,
} from './caravanas-rules'

const text = t.caravanas
type Caravanas = Extract<Choice, { type: 'caravanas' }>
type OwnMove = Extract<Extract<Move, { type: 'expansion' }>['move'], { type: 'caravanas' }>['move']

const VARIANTS = ['chronicles', 'gentle_robber', 'harbour_guild'] as const
const choiceOf = (choice: Choice): Caravanas => {
  if (choice.type !== 'caravanas') throw new Error(`${choice.type} is not Caravanas`)
  return choice
}
const ownMove = (move: Move): OwnMove | null =>
  move.type === 'expansion' && move.move.type === 'caravanas' ? move.move.move : null
const ownEvent = (event: GameEvent): CaravanasEvent | null =>
  event.type === 'expansion' && event.event.type === 'caravanas' ? event.event.event : null

const KINDS: Record<Scenario, OwnMove['type'][]> = {
  open_road: [],
  duel: ['grow_road', 'grow_settlement', 'banish_robber', 'ask_favour'],
  fair: ['sell', 'buy', 'buy_charter'],
  river_mills: ['build_bridge', 'build_mill', 'take_gift'],
  lanterns: ['place_bid', 'lead_caravan', 'camp'],
  coast_fires: ['recruit', 'ride'],
  workshops: ['load_order', 'drive', 'raise_wagon', 'pave', 'buy_with_coins'],
}

// ------------------------------------------------------------------------- the hands

/** Buys something for the board in the panel of the costs, and puts it there. */
async function offer(
  hands: Hands,
  piece: keyof typeof text.place.confirm,
  name: string,
  offered: string[][],
  ...keys: string[]
) {
  const confirm = text.place.confirm[piece]
  await openShop(hands)
  const button = named(hands.page, t.hand.buy.offerNamed(confirm, name))
  await button.scrollIntoViewIfNeeded()
  await press(hands, button)
  await placeAt(hands, offered, keys, t.placing.here(confirm), `placing-${piece}`)
}

/** Opens the sheet of the fair or of the wagon, from its button beside the end of the turn. */
async function openDeals(hands: Hands, scenario: 'fair' | 'workshops') {
  await press(hands, named(inBar(hands.page), text.act.open[scenario]))
  const sheet = hands.page.getByRole('dialog', { name: text.act.titles[scenario] })
  await expect(sheet).toBeVisible()
  await hands.look(scenario)
  return sheet
}

/** Buys what needs no place, in the panel of the costs. */
async function buy(hands: Hands, name: string) {
  await openShop(hands)
  const button = named(hands.page, name)
  await button.scrollIntoViewIfNeeded()
  await hands.look('shop-of-the-scenario')
  await send(hands, button)
}

async function perform(hands: Hands, view: SeatView, all: Move): Promise<void> {
  const { page } = hands
  const move = ownMove(all)!
  /** Every place where a move of this type may go, as the engine says. */
  const places = <Type extends OwnMove['type']>(
    type: Type,
    keyOf: (one: Extract<OwnMove, { type: Type }>) => string | null
  ) => [
    ...new Set(
      hands.legal.flatMap(one => {
        const own = ownMove(one)
        const key = own?.type === type ? keyOf(own as Extract<OwnMove, { type: Type }>) : null
        return key === null ? [] : [key]
      })
    ),
  ]
  const atEdge = ({ edge }: { edge: number }) => `edge-${edge}`
  const atCorner = ({ corner }: { corner: number }) => `corner-${corner}`
  const { act, place, prompt } = text
  switch (move.type) {
    case 'place_bid': {
      const add = page.locator('[data-add]')
      const open = named(inBar(page), text.bid.title)
      await expect(add.first().or(open).first()).toBeVisible()
      // Who closed the sheet to look at the board opens it again.
      if (!(await add.first().isVisible())) await press(hands, open)
      await expect(add).toHaveCount(RESOURCES.length)
      const clear = named(page, t.robber.discard.clear)
      if (await clear.isVisible()) await press(hands, clear)
      for (const [index, resource] of RESOURCES.entries())
        for (let count = 0; count < move.cards[resource]; count++)
          await press(hands, add.nth(index))
      await hands.look('bid')
      return send(hands, named(page, text.bid.send(sum(move.cards))))
    }
    case 'lead_caravan':
      return placeAt(
        hands,
        [places('lead_caravan', atEdge)],
        [atEdge(move)],
        t.placing.here(place.confirm.lead),
        'march'
      )
    case 'camp':
      await hands.look('camp')
      return send(hands, named(page, prompt.march.camp))
    case 'take_gift':
      await hands.look('gift')
      return send(hands, named(page, prompt.gift.take(move.resource)))
    case 'grow_road':
    case 'grow_settlement':
      return placeAt(
        hands,
        [[...places('grow_road', atEdge), ...places('grow_settlement', atCorner)]],
        [move.type === 'grow_road' ? atEdge(move) : atCorner(move)],
        t.placing.here(place.confirm.settlers),
        'settlers'
      )
    case 'banish_robber':
      return buy(hands, act.banish)
    case 'ask_favour':
      return buy(hands, act.askFavour(move.resource))
    case 'raise_wagon':
      return buy(hands, act.raise)
    case 'buy_with_coins':
      return buy(hands, act.buyWithCoins(move.resource))
    case 'buy_charter': {
      const { charters } = tableOf(view.public, 'fair')!
      return buy(hands, act.charter(CHARTERS[charters[view.seat]]))
    }
    case 'sell':
    case 'buy': {
      const price = tableOf(view.public, 'fair')!.prices[move.resource]
      const sheet = await openDeals(hands, 'fair')
      const name =
        move.type === 'sell' ? act.sell(move.resource, price) : act.buy(move.resource, price + 1)
      return send(hands, named(sheet, name))
    }
    case 'load_order': {
      const { origin, destination } = move.order
      const sheet = await openDeals(hands, 'workshops')
      return send(hands, named(sheet, act.loadOrder(origin, destination)))
    }
    case 'build_bridge':
      return offer(hands, 'build', act.bridge, [places('build_bridge', atEdge)], atEdge(move))
    case 'build_mill':
      return offer(hands, 'build', act.mill, [places('build_mill', atCorner)], atCorner(move))
    case 'recruit':
      return offer(hands, 'recruit', act.recruit, [places('recruit', atEdge)], atEdge(move))
    case 'drive':
      return offer(hands, 'drive', act.drive, [places('drive', atEdge)], atEdge(move))
    case 'pave':
      return offer(hands, 'pave', act.pave, [places('pave', atEdge)], atEdge(move))
    case 'ride': {
      const origins = places('ride', ({ origin }) => `edge-${origin}`)
      const targets = places('ride', ({ origin, target }) =>
        origin === move.origin ? `edge-${target}` : null
      )
      const steps = [`edge-${move.origin}`, `edge-${move.target}`]
      return offer(hands, 'ride', act.ride, [origins, targets], ...steps)
    }
  }
}

// ------------------------------------------------------------------------- the screen

const shares = (
  list: { seat: Seat; count: number }[],
  who: Parameters<ExpansionScreen['sentence']>[1]
) => list.map(({ seat, count }) => ({ who: who(seat), count }))

const sentence: ExpansionScreen['sentence'] = (all, who, game, later) => {
  const say = text.event
  const event = ownEvent(all)!
  const orNull = (seat: Seat | null) => (seat === null ? null : who(seat))
  const amounts = (gains: { seat: Seat; cards: Parameters<typeof t.game.resources>[0] }[]) =>
    gains.map(({ seat, cards }) => ({ who: who(seat), amounts: t.game.resources(cards) }))
  switch (event.type) {
    case 'chronicle_drawn':
      return say.chronicle_drawn(text.chronicle[event.event ?? 'quiet'].name, event.shuffled)
    case 'cards_granted':
      return say.cards_granted(amounts(event.gains))
    case 'robber_banished':
      return say.robber_banished(orNull(event.seat), !!tableOf(game, 'river_mills'))
    case 'gift_taken':
      return say.gift_taken(who(event.seat), event.resource, event.source)
    case 'favours_gained':
      return say.favours_gained(who(event.seat), event.count)
    case 'settlers_road':
    case 'settlers_settlement':
      return say[event.type]
    case 'fair_moved':
      return say.fair_moved(shares(event.coins, who))
    case 'card_sold':
    case 'card_bought':
      return say[event.type](who(event.seat), event.resource, event.coins)
    case 'charter_bought':
      return say.charter_bought(who(event.seat), event.coins)
    case 'keeper_changed':
      return say.keeper_changed(who(event.holder))
    case 'bids_opened':
      return say.bids_opened(orNull(event.guide), Math.max(...event.counts))
    case 'caravan_led':
      return say.caravan_led(orNull(event.lantern))
    case 'caravan_camped':
      return say.caravan_camped(shares(event.lanterns, who))
    case 'raider_landed':
      return say.raider_landed(event.raiders, orNull(event.beacon), amounts(event.lost))
    case 'raider_driven':
      return say.raider_driven(who(event.seat), event.resource, event.beacon)
    case 'order_loaded':
      return say.order_loaded(who(event.seat), event.order.origin, event.order.destination)
    case 'order_delivered': {
      const { seat, order, coins, joined, hosts } = event
      const isPair = (a: Order, b: Order) =>
        [a.origin, a.destination].sort().join() === [b.origin, b.destination].sort().join()
      const after = later.flatMap(one => {
        const own = ownEvent(one)
        return own?.type === 'order_delivered' && own.seat === seat && own.joined ? [own.order] : []
      })
      const { joined: now } = tableOf(game, 'workshops')!.wagons[seat]
      const then = now.filter(pair => !after.some(one => isPair(one, pair)))
      const before = then.filter(pair => !isPair(pair, order))
      const closed = joined && isRound(game, then) && !isRound(game, before)
      return say.order_delivered(who(seat), order.origin, order.destination, {
        coins,
        joined,
        closed,
        hosts: hosts.map(who),
      })
    }
    case 'wagon_raised':
      return say.wagon_raised(who(event.seat), event.level)
    default:
      return say[event.type](who(event.seat))
  }
}

const mine = (list: { seat: Seat }[], seat: Seat) => list.filter(one => one.seat === seat).length

function factsOf(game: PublicView, seat: Seat): Fact[] {
  const { table, variants } = partOf(game)
  const say = text.panel
  const own = ((): Fact[] => {
    const one = (value: number, label: string, award?: string | false) => ({ value, label, award })
    switch (table.type) {
      case 'open_road':
        return []
      case 'duel':
        return [one(table.favours[seat], say.favours(table.favours[seat]))]
      case 'fair':
        return [
          one(table.coins[seat], say.coins(table.coins[seat])),
          one(table.charters[seat], say.charters(table.charters[seat])),
        ]
      case 'river_mills': {
        const bridges = bridgesOf(game, seat)
        const mills = table.mills.filter(at => game.buildings[at]?.seat === seat).length
        return [
          one(bridges, say.bridges(bridges), table.keeper === seat && say.keeper),
          one(mills, say.mills(mills)),
        ]
      }
      case 'lanterns':
        return [one(table.lanterns[seat], say.lanterns(table.lanterns[seat]))]
      case 'coast_fires': {
        const beacons = table.beacons.filter(owner => owner === seat).length
        const riders = mine(table.riders, seat)
        return [one(beacons, say.beacons(beacons)), one(riders, say.riders(riders))]
      }
      case 'workshops': {
        const { joined, level } = table.wagons[seat]
        return [
          one(table.coins[seat], say.coins(table.coins[seat])),
          one(joined.length, say.joined(joined.length)),
          one(level, say.wagon(level)),
        ]
      }
    }
  })()
  const ports = portsOf(game, seat)
  return variants.harbour_guild ? [...own, { value: ports, label: say.ports(ports) }] : own
}

/** The totals of this chapter: after a 7 it is over (CF-CHR-2). */
function chapterOf({ chronicles }: ReturnType<typeof partOf>): number[] {
  const totals = (chronicles?.drawn ?? []).map(([a, b]) => a + b)
  const out = totals.at(-1) === 7 ? [] : totals
  return [...new Set(out)].sort((a, b) => a - b)
}

const nextFair = (game: PublicView, hex: number) => {
  const ring = ringOf(game)
  return ring[(ring.indexOf(hex) + 1) % ring.length]
}

function dealsLeft(game: PublicView, seat: Seat): number {
  const { hex, deals } = tableOf(game, 'fair')!
  const isThere = mapOf(game).hexes[hex].corners.some(at => game.buildings[at]?.seat === seat)
  return Math.max(0, (isThere ? 5 : 3) - deals)
}

function panel({ seat, public: game }: SeatView, names: string[]): string[] {
  const part = partOf(game)
  const { table, chronicles, event } = part
  const say = text.panel
  const isMine = game.phase.type === 'main' && game.phase.turn.active === seat
  const own = (() => {
    switch (table.type) {
      case 'open_road':
        return []
      case 'duel': {
        const roads = game.roads.filter(owner => owner === SETTLERS).length
        const homes = game.buildings.filter(one => one?.seat === SETTLERS).length
        return [say.favours(table.favours[seat]), say.settlers(roads, homes)]
      }
      case 'fair': {
        const next = placeName(game, 'hex', nextFair(game, table.hex))
        return [
          ...RESOURCES.map(one => say.price(one, table.prices[one])),
          say.nextFair(next),
          ...(isMine ? [say.deals(dealsLeft(game, seat))] : []),
        ]
      }
      case 'river_mills':
        return [table.keeper === null ? say.noKeeper : say.keeperIs(names[table.keeper])]
      case 'lanterns': {
        const phase = phaseOf(game)
        return [
          say.ofLanterns(table.lanterns[seat], lanternsForPoint(game)),
          ...(phase?.type === 'bid'
            ? phase.bids.map(
                bid => `${names[bid.seat]}${bid.placed ? say.bidPlaced : say.bidMissing}`
              )
            : []),
        ]
      }
      case 'coast_fires':
        return [
          say.raidedHexes(table.raiders.filter(count => count > 0).length),
          say.ridersLeft(3 - mine(table.riders, seat)),
        ]
      case 'workshops': {
        const { level, strength, joined, load } = table.wagons[seat]
        return [
          ...[...table.open, ...load].map(order =>
            say.order(order.origin, order.destination, payOf(game, order))
          ),
          say.closedOrders(table.closed),
          say.wagon(level),
          say.strength(strength),
          ...joined.map(({ origin, destination }) => say.pair(origin, destination)),
          ...(isRound(game, joined) ? [say.round] : []),
        ]
      }
    }
  })()
  return [
    text.scenarios[table.type].name,
    ...own,
    ...(event ? [say.happening(text.chronicle[event].name)] : []),
    ...(chronicles
      ? [text.chronicle[chronicles.next].name, `${say.drawnChronicles(chapterOf(part))}.`]
      : []),
  ]
}

function strip({ seat, public: game }: SeatView): string[] {
  const { table, chronicles } = partOf(game)
  const say = text.panel
  const hidden = [say.wagon(1), say.wagon(2), say.wagon(3), say.charters(0)]
  return [
    ...factsOf(game, seat)
      .filter(({ label }) => !hidden.includes(label) && !/privilegio/.test(label))
      .map(({ value, label }) => `${value}${label}.`),
    ...(table.type === 'fair'
      ? RESOURCES.map(one => `${table.prices[one]}${say.price(one, table.prices[one])}.`)
      : []),
    ...(table.type === 'coast_fires'
      ? [`${say.raidedHexes(table.raiders.filter(count => count > 0).length)}.`]
      : []),
    ...(chronicles ? [say.nextShort(text.chronicle[chronicles.next].name)] : []),
  ]
}

function things(game: PublicView): string[] {
  const { table } = partOf(game)
  const colour = (seat: Seat) => game.players[seat].colour
  const list = (() => {
    switch (table.type) {
      case 'open_road':
      case 'duel':
        return []
      case 'fair':
        return ['fair fair', 'next-fair fair']
      case 'river_mills':
        return table.mills.map(at => `mill-${at} mill`)
      case 'lanterns':
        return ['caravan caravan']
      case 'coast_fires':
        return [
          ...table.raiders.flatMap((n, hex) => (n > 0 ? [`raiders-${hex} raiders-${n}`] : [])),
          ...table.beacons.flatMap((seat, hex) =>
            seat === null ? [] : [`beacon-${hex} beacon-${colour(seat)}`]
          ),
          ...table.riders.map(({ edge, seat }) => `rider-${edge} rider-${colour(seat)}`),
        ]
      case 'workshops':
        return [
          ...workshopsOf(game).map((_, id) => `workshop-${id} workshop-${id + 1}`),
          ...table.wagons.flatMap(({ corner }, seat) =>
            corner === null ? [] : [`wagon-${seat} wagon-${colour(seat)}`]
          ),
        ]
    }
  })()
  return list.map(one => one.replace(' ', ' caravanas/'))
}

function described(game: PublicView, colours: string[]): string[] {
  const { table } = partOf(game)
  const say = text.board
  const at = (kind: 'hex' | 'corner' | 'edge', id: number) => placeName(game, kind, id)
  const own = ((): string[] => {
    switch (table.type) {
      case 'open_road':
        return []
      case 'duel':
        return [
          ...game.buildings.flatMap((one, corner) =>
            one?.seat === SETTLERS ? [say.settlersSettlement(at('corner', corner))] : []
          ),
          ...game.roads.flatMap((seat, edge) =>
            seat === SETTLERS ? [say.settlersRoad(at('edge', edge))] : []
          ),
        ]
      case 'fair':
        return [say.fair(at('hex', table.hex)), say.nextFair(at('hex', nextFair(game, table.hex)))]
      case 'river_mills': {
        const river = riverOf(game)
        const lakes = game.board.hexes.filter(({ type }) => type === 'desert').length
        return [
          `${say.river(river.length)} ${river.map(edge => at('edge', edge)).join('; ')}`,
          say.lakes(lakes),
          ...river.flatMap(edge => {
            const seat = game.roads[edge]
            return seat === null ? [] : [say.bridge(colours[seat], at('edge', edge))]
          }),
          ...table.mills.map(mill =>
            say.mill(colours[game.buildings[mill]!.seat], at('corner', mill))
          ),
        ]
      }
      case 'lanterns':
        return [say.caravan(at('corner', table.caravan))]
      case 'coast_fires':
        return [
          ...table.raiders.flatMap((n, hex) => (n > 0 ? [say.raiders(n, at('hex', hex))] : [])),
          ...table.beacons.flatMap((seat, hex) =>
            seat === null ? [] : [say.beacon(colours[seat], at('hex', hex))]
          ),
          ...table.riders.map(({ edge, seat, rode }) =>
            say.rider(colours[seat], rode, at('edge', edge))
          ),
        ]
      case 'workshops':
        return [
          ...workshopsOf(game).map((corner, id) => say.workshop(id, at('corner', corner))),
          ...table.wagons.flatMap(({ corner, load }, seat) => {
            const goods = load.map(one => say.goods(one.origin, one.destination))
            return corner === null ? [] : [say.wagon(colours[seat], goods, at('corner', corner))]
          }),
          ...table.paved.map(edge => say.paved(at('edge', edge))),
        ]
    }
  })()
  return own.length === 0
    ? []
    : [say.title(text.scenarios[table.type].name), ...own.map(one => `${one}.`)]
}

const screen: ExpansionScreen = {
  sentence,
  actorOf(all) {
    const event = ownEvent(all)
    if (!event) return null
    if (event.type === 'keeper_changed') return event.holder
    if (event.type === 'bids_opened') return event.guide
    return 'seat' in event ? event.seat : null
  },
  prompt({ seat, public: game }, names) {
    const phase = phaseOf(game)
    const say = text.prompt
    switch (phase?.type) {
      case 'bid': {
        const waiting = phase.bids.filter(({ placed }) => !placed).map(bid => bid.seat)
        const isDone = !waiting.includes(seat)
        return {
          own: say.bid.own,
          other: isDone ? say.bid.other(waiting.map(at => names[at])) : '',
        }
      }
      case 'march':
        return { own: say.march.own(phase.steps), other: say.march.other(names[phase.guide]) }
      case 'gift': {
        const count = phase.owed.find(owed => owed.seat === seat)?.count ?? 0
        const others = phase.owed.map(owed => names[owed.seat])
        return { own: say.gift.own(count), other: say.gift.other(others) }
      }
      case 'settlers':
        return { own: say.settlers.own, other: say.settlers.other(names[game.must_act[0]]) }
      default:
        throw new Error('not a phase of Caravanas')
    }
  },
  dice(game) {
    const phase = phaseOf(game)
    return phase && 'dice' in phase ? phase.dice : null
  },
  picture(game, at, id) {
    if (at === 'corner')
      return game.buildings[id]?.seat === SETTLERS && tableOf(game, 'duel')
        ? 'caravanas/settler-settlement'
        : null
    const seat = game.roads[id]
    if (seat === null) return null
    if (tableOf(game, 'duel') && seat === SETTLERS) return 'caravanas/settler-road'
    const isBridge = tableOf(game, 'river_mills') && riverOf(game).includes(id)
    return isBridge ? `caravanas/bridge-${game.players[seat].colour}` : null
  },
  things,
  described,
  // A plate has room for two. The strip and the help have them all.
  facts: (game, seat) => factsOf(game, seat).slice(0, 2),
  panel,
  strip,
}

// ------------------------------------------------------------------------- what may be told

const TABLE: Record<Scenario, string[]> = {
  open_road: [],
  duel: ['favours'],
  fair: ['coins', 'charters', 'prices', 'hex', 'deals'],
  river_mills: ['mills', 'keeper'],
  lanterns: ['caravan', 'lanterns', 'guide'],
  coast_fires: ['raiders', 'beacons', 'riders'],
  workshops: ['coins', 'wagons', 'open', 'closed', 'paved'],
}

/** CF-INFO-1: the order of the two decks, and an unfinished bid. */
function leaks(game: PublicView): string[] {
  const found: string[] = []
  const only = (value: object, keys: string[], where: string) => {
    for (const key of Object.keys(value))
      if (!keys.includes(key)) found.push(`${where} has the unknown key ${key}`)
  }
  const part = partOf(game)
  only(part, ['type', 'variants', 'chronicles', 'event', 'table'], 'the expansion')
  if (part.chronicles) only(part.chronicles, ['drawn', 'next'], 'the chronicles')
  only(part.table, ['type', ...TABLE[part.table.type]], part.table.type)
  if (part.table.type === 'workshops' && typeof part.table.closed !== 'number')
    found.push('the closed orders are open')
  const phase = phaseOf(game)
  if (phase?.type === 'bid')
    for (const bid of phase.bids) only(bid, ['seat', 'placed'], `the bid of seat ${bid.seat}`)
  return found
}

export const caravanas: ExpansionPlay = {
  start: {
    type: 'caravanas',
    scenario: 'open_road',
    variants: { chronicles: true, gentle_robber: true, harbour_guild: true },
  },
  parse([scenario, variants = '']) {
    const on = variants.split(',').filter(Boolean)
    if (!(scenario in KINDS))
      throw new Error(`no scenario ${scenario}: ${Object.keys(KINDS).join()}`)
    for (const name of on)
      if (!VARIANTS.some(one => one === name))
        throw new Error(`no variant ${name}: ${VARIANTS.join()}`)
    return {
      type: 'caravanas',
      scenario: scenario as Scenario,
      variants: {
        chronicles: on.includes('chronicles'),
        gentle_robber: on.includes('gentle_robber'),
        harbour_guild: on.includes('harbour_guild'),
      },
    }
  },
  seats: choice => (choiceOf(choice).scenario === 'duel' ? [2] : null),
  async choose(page, choice) {
    const { scenario, variants } = choiceOf(choice)
    await page.getByLabel(text.scenario).selectOption({ label: text.scenarios[scenario].name })
    // The open road takes a variant by itself and keeps the last one: first on, then off.
    for (const isOn of [true, false])
      for (const name of VARIANTS) {
        if (variants[name] !== isOn) continue
        const toggle = page.getByRole('switch', { name: text.variants[name].name })
        if ((await toggle.isChecked()) !== isOn) await toggle.click()
        await expect(toggle).toBeChecked({ checked: isOn })
      }
    await expect(page.getByLabel(text.scenario)).toHaveValue(scenario)
  },
  kinds(choice) {
    const { scenario, variants } = choiceOf(choice)
    const own: string[] = KINDS[scenario]
    return variants.chronicles && !own.includes('take_gift') ? [...own, 'take_gift'] : own
  },
  kindOf: move => ownMove(move)?.type ?? null,
  wish(_, legal, made) {
    const open = legal.filter(one => {
      const own = ownMove(one)
      return own && !made.has(own.type)
    })
    // The middle one: the first is often the edge of the board, and a sale of the only card.
    return open[Math.floor(open.length / 2)] ?? null
  },
  perform,
  rules: caravanasRules,
  screen,
  leaks,
}
