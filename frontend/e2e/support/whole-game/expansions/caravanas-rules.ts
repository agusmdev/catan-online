/**
 * contracts/caravanas.md for the referee: every number and every rule of the expansion, worked out
 * again. It uses nothing of the engine and nothing of the app.
 */
import type {
  GameEvent,
  PublicView,
  Resource,
  ResourceCounts,
  Seat,
} from '../../../../src/types/play'
import { cards, isOpen, mapOf, NONE, otherEnd, RESOURCES, roadPlaces, sum, yieldOf } from '../board'
import { same, show, type Cards, type HouseRules, type Ledger, type Report } from '../referee'

export type CaravanasView = Extract<NonNullable<PublicView['expansion']>, { type: 'caravanas' }>
export type Scenario = CaravanasView['table']['type']
export type Table<Type extends Scenario> = Extract<CaravanasView['table'], { type: Type }>
type Phase = Extract<PublicView['phase'], { type: 'expansion' }>['phase']
export type CaravanasPhase = Extract<Phase, { type: 'caravanas' }>['phase']
export type CaravanasEvent = Extract<
  Extract<GameEvent, { type: 'expansion' }>['event'],
  { type: 'caravanas' }
>['event']
export type Order = Table<'workshops'>['open'][number]
type Chronicle = NonNullable<CaravanasView['event']>

export const partOf = ({ expansion }: PublicView): CaravanasView => {
  if (expansion?.type !== 'caravanas') throw new Error('a game without Caravanas')
  return expansion
}
export function tableOf<Type extends Scenario>(game: PublicView, type: Type): Table<Type> | null {
  const { table } = partOf(game)
  return table.type === type ? (table as Table<Type>) : null
}
export const phaseOf = ({ phase }: PublicView): CaravanasPhase | null =>
  phase.type === 'expansion' && phase.phase.type === 'caravanas' ? phase.phase.phase : null

const isLarge = ({ players }: PublicView) => players.length > 4

/** CF-CFG-1, CF-CFG-3 */
const GOAL: Record<Scenario, number> = {
  open_road: 10,
  duel: 10,
  fair: 12,
  river_mills: 11,
  lanterns: 12,
  coast_fires: 12,
  workshops: 14,
}
/** CF-CHR-3, in the order of the wheel. */
const WHEEL: Chronicle[] = [
  'fair_wind',
  'soft_rain',
  'road_crew',
  'amnesty',
  'deep_vein',
  'merchantmen',
  'open_hand',
]
/** CF-FAIR-4 */
export const ringOf = (game: PublicView) =>
  isLarge(game) ? [4, 5, 10, 16, 21, 25, 24, 19, 13, 8] : [5, 4, 8, 13, 14, 10]
/** CF-FAIR-6 */
export const CHARTERS = [14, 18, 22]
/** CF-MILL-1, by corners. */
const armsOf = (game: PublicView) =>
  isLarge(game)
    ? [
        [30, 36, 43, 50, 56, 62, 67, 71, 75],
        [42, 35, 28, 34, 27],
        [44, 37, 31, 38, 32],
      ]
    : [
        [13, 18, 24, 30, 36, 41, 45, 49],
        [33, 28, 34, 29, 23],
      ]
/** CF-SHOP-1 */
export const workshopsOf = (game: PublicView) =>
  isLarge(game) ? [12, 14, 34, 38, 60, 62] : [13, 17, 19, 34, 36]
/** CF-SHOP-4 */
const STRENGTH = [6, 8, 10]
/** CF-DUEL-1: the free settlers, who are no player. */
export const SETTLERS = 2

/** The edges of the river. */
export function riverOf(game: PublicView): number[] {
  const { edges } = mapOf(game)
  return armsOf(game).flatMap(arm =>
    arm.slice(1).map((corner, index) => {
      const ends = [arm[index], corner]
      return edges.find(({ corners }) => corners.every(end => ends.includes(end)))!.edge
    })
  )
}
const isRiver = (game: PublicView, edge: number) =>
  !!tableOf(game, 'river_mills') && riverOf(game).includes(edge)

/** Different ports with a building of this player (CF-GUILD-1). */
export const portsOf = (game: PublicView, seat: Seat) =>
  game.board.ports.filter(({ edge }) =>
    mapOf(game).edges[edge].corners.some(corner => game.buildings[corner]?.seat === seat)
  ).length

/** CF-LAN-8 */
export const lanternsForPoint = (game: PublicView) => (isLarge(game) ? 3 : 6)

export const bridgesOf = (game: PublicView, seat: Seat) =>
  riverOf(game).filter(edge => game.roads[edge] === seat).length

/** Whether the pairs link all the workshops (CF-SHOP-7). */
export function isRound(game: PublicView, pairs: readonly Order[]): boolean {
  const linked = new Set([0])
  for (let before = 0; before < linked.size; ) {
    before = linked.size
    for (const { origin, destination } of pairs)
      if (linked.has(origin) || linked.has(destination)) linked.add(origin).add(destination)
  }
  return linked.size === workshopsOf(game).length
}
const isSamePair = (a: Order, b: Order) =>
  same([a.origin, a.destination].sort(), [b.origin, b.destination].sort())

/** Edges on the shortest way between two corners. */
function wayBetween(game: PublicView, from: number, to: number): number {
  const { corners } = mapOf(game)
  let reached = new Set([from])
  for (let steps = 0; ; steps++) {
    if (reached.has(to)) return steps
    reached = new Set([...reached, ...[...reached].flatMap(at => corners[at].neighbours)])
  }
}
/** CF-SHOP-2 */
export const payOf = (game: PublicView, { origin, destination }: Order) =>
  wayBetween(game, workshopsOf(game)[origin], workshopsOf(game)[destination])

/** CF-GEN-1 */
const trails = ({ players }: PublicView, seat: Seat) => {
  const points = players.map(one => one.public_points)
  return points[seat] === Math.min(...points) && points[seat] < Math.max(...points)
}

/** CF-WIN-1 */
function pointsOf(game: PublicView, seat: Seat): number {
  const { table, variants } = partOf(game)
  const ports = variants.harbour_guild ? Math.min(2, Math.max(0, portsOf(game, seat) - 1)) : 0
  const own = (() => {
    switch (table.type) {
      case 'open_road':
      case 'duel':
        return 0
      case 'fair':
        return table.charters[seat]
      case 'river_mills': {
        const mills = table.mills.filter(corner => game.buildings[corner]?.seat === seat).length
        return mills + (table.keeper === seat ? 2 : 0)
      }
      case 'lanterns':
        return Math.floor(table.lanterns[seat] / lanternsForPoint(game))
      case 'coast_fires':
        return table.beacons.filter(one => one === seat).length
      case 'workshops': {
        const { joined } = table.wagons[seat]
        return joined.length + (isRound(game, joined) ? 2 : 0)
      }
    }
  })()
  return ports + own
}

function judgeTable(game: PublicView, check: Report) {
  const { table } = partOf(game)
  const { hexes, corners } = mapOf(game)
  switch (table.type) {
    case 'fair': {
      const prices = Object.values(table.prices)
      const isRight = prices.every(price => price >= 1 && price <= 5)
      check('CF-INV-3', isRight, () => `prices ${prices}`)
      check('CF-INV-3', Math.min(...table.coins) >= 0, () => `coins ${table.coins}`)
      check('CF-FAIR-4', ringOf(game).includes(table.hex), () => `the fair is on ${table.hex}`)
      check('CF-FAIR-6', Math.max(...table.charters) <= 3, () => `charters ${table.charters}`)
      break
    }
    case 'duel':
      check('CF-DUEL-4', Math.max(...table.favours) <= 5, () => `favours ${table.favours}`)
      break
    case 'river_mills':
      for (const mill of table.mills)
        check(
          'CF-MILL-3',
          !!game.buildings[mill] && armsOf(game).flat().includes(mill),
          () => `a mill on corner ${mill}`
        )
      break
    case 'coast_fires': {
      const coast = hexes.map(({ corners: around }) =>
        around.some(corner => corners[corner].hexes.length < 3)
      )
      table.raiders.forEach((count, hex) => {
        const isRight = count === 0 || (count <= 2 && coast[hex] && table.beacons[hex] === null)
        check('CF-INV-3', isRight, () => `${count} raiders on hex ${hex}`)
      })
      const edges = new Set(table.riders.map(({ edge }) => edge))
      check('CF-INV-3', edges.size === table.riders.length, () => 'two riders on one edge')
      break
    }
    case 'workshops':
      for (const corner of workshopsOf(game))
        check('CF-SHOP-1', !game.buildings[corner], () => `a building on workshop ${corner}`)
      check('CF-INV-3', Math.min(...table.coins) >= 0, () => `coins ${table.coins}`)
  }
}

/** The table of the scenario, moved on by the events of one move and by nothing else. */
class Book implements Ledger {
  private readonly part: CaravanasView
  private at: number
  private dice: [number, number] | null = null
  private isNewPart = false
  private isDriven = false
  private readonly active: Seat | null

  constructor(
    private readonly was: PublicView,
    private readonly cards: Cards,
    private readonly check: Report
  ) {
    this.part = structuredClone(partOf(was))
    this.at = was.robber
    this.active = 'turn' in was.phase ? was.phase.turn.active : null
  }

  private get map() {
    return mapOf(this.was)
  }
  private table<Type extends Scenario>(type: Type): Table<Type> {
    if (this.part.table.type !== type) throw new Error(`an event of ${type} in another scenario`)
    return this.part.table as Table<Type>
  }
  private isMine(seat: Seat, what: string) {
    this.check('R-TURN-6', seat === this.active, () => `seat ${seat} ${what}, not ${this.active}`)
  }
  private readonly count = (seat: Seat, corners: readonly number[], ofEach: [number, number]) =>
    corners.reduce((all, corner) => {
      const building = this.was.buildings[corner]
      return all + (building?.seat === seat ? ofEach[building.piece === 'city' ? 1 : 0] : 0)
    }, 0)
  /** The same for everybody at the table, without who gets nothing. */
  private readonly shares = (corners: readonly number[], ofEach: [number, number]) =>
    this.was.players.flatMap(({ seat }) => {
      const count = this.count(seat, corners, ofEach)
      return count > 0 ? [{ seat, count }] : []
    })

  robber = () => this.at

  gives = (hex: number, seat: Seat, isCity: boolean): number => {
    const { was, part, at } = this
    const base = isCity ? 2 : 1
    // CF-GEN-3
    if (hex === at) return part.variants.gentle_robber && trails(was, seat) ? 1 : 0
    const { table, event } = part
    // CF-FIRE-3
    if (table.type === 'coast_fires' && table.raiders[hex] >= 2) return 0
    const resource = yieldOf(was, hex)!.resource
    const isWet = event === 'soft_rain' && (resource === 'wheat' || resource === 'wool')
    const isDeep = event === 'deep_vein' && (resource === 'brick' || resource === 'ore')
    const isCamp = table.type === 'lanterns' && this.map.hexes[hex].corners.includes(table.caravan)
    return base + (isWet || isDeep ? 1 : 0) + (isCamp ? 1 : 0)
  }

  hear = (event: GameEvent) => {
    const { part, check } = this
    if (event.type === 'expansion' && event.event.type === 'caravanas')
      return this.own(event.event.event)
    if (event.type === 'robber_moved') this.at = event.hex
    if (event.type === 'dice_rolled') {
      this.dice = event.dice
      const { chronicles } = part
      if (chronicles) {
        const total = event.dice[0] + event.dice[1]
        const isNew = !chronicles.drawn.some(one => same(one, event.dice))
        check('CF-CHR-1', isNew, () => `${event.dice} came twice in a chapter`)
        const isAgain = chronicles.drawn.some(([a, b]) => a + b === total)
        const due = total !== 7 && isAgain ? chronicles.next : null
        check('CF-CHR-3', part.event === due, () => `${part.event}, not ${due}, for ${event.dice}`)
        chronicles.drawn.push(event.dice)
        if (due) chronicles.next = WHEEL[(WHEEL.indexOf(due) + 1) % WHEEL.length]
      }
    }
    if (event.type === 'turn_started') this.nextPart(event.seat, event.number)
    if (event.type === 'settlement_built' && event.source === 'setup') {
      const isSecond = this.was.buildings.some(one => one?.seat === event.seat)
      if (part.table.type === 'workshops' && isSecond)
        part.table.wagons[event.seat].corner = event.corner
    }
    if (event.type === 'road_built' && part.table.type === 'river_mills')
      check('CF-MILL-2', !isRiver(this.was, event.edge), () => `a road on river ${event.edge}`)
  }

  private nextPart(seat: Seat, number: number) {
    const { part, was } = this
    this.isNewPart = true
    part.event = null
    const { table } = part
    if (table.type === 'fair') table.deals = 0
    if (table.type === 'coast_fires') for (const rider of table.riders) rider.rode = false
    if (table.type === 'workshops')
      table.wagons.forEach((wagon, owner) => {
        wagon.strength = owner === seat ? STRENGTH[wagon.level - 1] : 0
      })
    // A round starts with the first part of a turn of the first player.
    const isWhole = !isLarge(was) || number % 2 === 1
    this.isRoundStart =
      number > 1 && isWhole && 'turn' in was.phase && seat === was.phase.turn.first
  }
  private isRoundStart = false

  /** Pays with coins, and says when there were not enough. */
  private spend(coins: number[], seat: Seat, price: number, rule: string) {
    this.check(rule, coins[seat] >= price, () => `seat ${seat} pays ${price} of ${coins[seat]}`)
    coins[seat] -= price
  }
  /** CF-COIN-1 */
  private earn(coins: number[], seat: Seat, more: number) {
    coins[seat] = Math.min(500, coins[seat] + more)
  }

  private own(event: CaravanasEvent) {
    const { part, was, check, active, map } = this
    const { pay, take, supply } = this.cards
    const one = (resource: Resource) => cards({ [resource]: 1 })
    switch (event.type) {
      case 'chronicle_drawn': {
        const { chronicles } = part
        if (!chronicles) return check('CF-CHR-1', false, () => 'a card without the chronicles')
        const last = chronicles.drawn.at(-1)
        const isClosed = !!last && last[0] + last[1] === 7
        check('CF-CHR-2', event.shuffled === isClosed, () => `after ${show(last)}`)
        if (isClosed) chronicles.drawn = []
        part.event = event.event
        return
      }
      case 'cards_granted': {
        const left = supply()
        const due = was.players.map(() => ({ ...NONE }))
        const give = (seat: Seat, resource: Resource) => {
          if (left[resource] === 0) return
          left[resource] -= 1
          due[seat][resource] += 1
        }
        if (part.event === 'road_crew') {
          give(active!, 'wood')
          give(active!, 'brick')
        } else {
          check('CF-CHR-3', part.event === 'merchantmen', () => `cards of ${part.event}`)
          for (const { seat: step } of was.players) {
            const seat = (active! + step) % was.players.length
            for (const port of was.board.ports)
              if (
                port.type === 'resource' &&
                this.count(seat, map.edges[port.edge].corners, [1, 1])
              )
                give(seat, port.resource)
          }
        }
        const gains = due.flatMap((gain, seat) => (sum(gain) > 0 ? [{ seat, cards: gain }] : []))
        const inOrder = [...event.gains].sort((a, b) => a.seat - b.seat)
        check('CF-CHR-3', same(inOrder, gains), () => `${show(event.gains)}, not ${show(gains)}`)
        due.forEach((gain, seat) => take(seat, gain))
        return
      }
      case 'robber_banished': {
        const home = was.board.hexes.findIndex(({ type }) => type === 'desert')
        check('CF-CHR-3', event.hex === home, () => `the robber goes to ${event.hex}, not ${home}`)
        check('CF-DUEL-5', event.origin === this.at, () => `it was on ${this.at}`)
        this.at = event.hex
        if (event.seat !== null) {
          this.isMine(event.seat, 'spends a favour')
          this.spend(this.table('duel').favours, event.seat, 1, 'CF-DUEL-5')
          check('CF-DUEL-5', event.origin !== home, () => 'it was there already')
        } else check('CF-CHR-3', part.event === 'amnesty', () => `the robber in ${part.event}`)
        return
      }
      case 'gift_taken': {
        const { seat, resource, source } = event
        check('CF-GIFT-1', supply()[resource] > 0, () => `no ${resource} in the supply`)
        take(seat, one(resource))
        if (source === 'favours') this.spend(this.table('duel').favours, seat, 2, 'CF-DUEL-5')
        if (source === 'coins') this.spend(this.table('workshops').coins, seat, 4, 'CF-SHOP-8')
        if (source !== 'gift') return this.isMine(seat, `takes a card for ${source}`)
        const phase = phaseOf(was)
        const isOwed = phase?.type === 'gift' && phase.owed.some(owed => owed.seat === seat)
        return check('CF-GIFT-1', isOwed, () => `seat ${seat} takes a gift that is not due`)
      }
      case 'favours_gained': {
        const { favours } = this.table('duel')
        const [me, rival] = [event.seat, 1 - event.seat].map(at => was.players[at].public_points)
        const due = Math.min(rival - me >= 3 ? 2 : rival > me ? 1 : 0, 5 - favours[event.seat])
        check('CF-DUEL-4', event.count === due, () => `${event.count} favours, not ${due}`)
        this.isFavoured = true
        favours[event.seat] += event.count
        return
      }
      case 'settlers_road': {
        const isLegal = roadPlaces(was, SETTLERS).includes(event.edge)
        check('CF-DUEL-3', isLegal, () => `the settlers build a road on edge ${event.edge}`)
        return this.isMine(event.seat, 'grows the settlers')
      }
      case 'settlers_settlement': {
        const isJoined = map.corners[event.corner].edges.some(edge => was.roads[edge] === SETTLERS)
        const isLegal = isOpen(was, event.corner) && isJoined
        check('CF-DUEL-3', isLegal, () => `the settlers settle on corner ${event.corner}`)
        return this.isMine(event.seat, 'grows the settlers')
      }
      case 'fair_moved': {
        const table = this.table('fair')
        const ring = ringOf(was)
        const next = ring[(ring.indexOf(table.hex) + 1) % ring.length]
        check('CF-FAIR-5', this.isRoundStart, () => 'the fair moves inside a round')
        check('CF-FAIR-4', event.hex === next, () => `the fair goes to ${event.hex}, not ${next}`)
        table.hex = event.hex
        for (const resource of RESOURCES)
          table.prices[resource] -= Math.sign(table.prices[resource] - 3)
        const due = this.shares(map.hexes[event.hex].corners, [2, 4])
        check('CF-FAIR-5', same(event.coins, due), () => `${show(event.coins)}, not ${show(due)}`)
        for (const { seat, count } of due) this.earn(table.coins, seat, count)
        this.isMoved = true
        return
      }
      case 'card_sold':
      case 'card_bought': {
        const table = this.table('fair')
        const { seat, resource, coins } = event
        const isSale = event.type === 'card_sold'
        const price = table.prices[resource] + (isSale ? 0 : 1)
        this.isMine(seat, 'deals')
        const most = this.count(seat, map.hexes[table.hex].corners, [1, 1]) > 0 ? 5 : 3
        check('CF-FAIR-3', table.deals < most, () => `deal ${table.deals + 1} of ${most}`)
        check('CF-FAIR-2', coins === price, () => `${coins} coins, not ${price}`)
        table.deals += 1
        if (isSale) {
          pay(seat, one(resource), 'CF-FAIR-2')
          this.earn(table.coins, seat, price)
          table.prices[resource] = Math.max(1, table.prices[resource] - 1)
        } else {
          check('CF-FAIR-2', supply()[resource] > 0, () => `no ${resource} in the supply`)
          this.spend(table.coins, seat, price, 'CF-FAIR-2')
          take(seat, one(resource))
          table.prices[resource] = Math.min(5, table.prices[resource] + 1)
        }
        return
      }
      case 'charter_bought': {
        const table = this.table('fair')
        this.isMine(event.seat, 'buys a charter')
        const price = CHARTERS[table.charters[event.seat]]
        check('CF-FAIR-6', event.coins === price, () => `${event.coins} coins, not ${price}`)
        this.spend(table.coins, event.seat, price, 'CF-FAIR-6')
        table.charters[event.seat] += 1
        return
      }
      case 'bridge_built': {
        const { seat, edge } = event
        this.isMine(seat, 'builds a bridge')
        const isLegal = isRiver(was, edge) && roadPlaces(was, seat).includes(edge)
        check('CF-MILL-2', isLegal, () => `seat ${seat} builds a bridge on edge ${edge}`)
        return pay(seat, cards({ wood: 2, brick: 1 }), 'CF-MILL-2')
      }
      case 'mill_built': {
        const { seat, corner } = event
        const table = this.table('river_mills')
        this.isMine(seat, 'builds a mill')
        const isBank = armsOf(was).flat().includes(corner)
        const isLegal =
          isBank && was.buildings[corner]?.seat === seat && !table.mills.includes(corner)
        check('CF-MILL-3', isLegal, () => `seat ${seat} builds a mill on corner ${corner}`)
        const mine = table.mills.filter(mill => was.buildings[mill]?.seat === seat)
        check('CF-MILL-3', mine.length < 2, () => `seat ${seat} builds a third mill`)
        table.mills.push(corner)
        return pay(seat, cards({ wood: 2, wheat: 1, ore: 1 }), 'CF-MILL-3')
      }
      case 'keeper_changed': {
        const table = this.table('river_mills')
        check('CF-MILL-4', event.previous === table.keeper, () => `it was ${table.keeper}`)
        table.keeper = event.holder
        return
      }
      case 'bid_placed': {
        const phase = phaseOf(was)
        const isDue =
          phase?.type === 'bid' && phase.bids.some(bid => bid.seat === event.seat && !bid.placed)
        return check('CF-LAN-2', isDue, () => `seat ${event.seat} bids again`)
      }
      case 'bids_opened': {
        const table = this.table('lanterns')
        const { counts, guide, paid } = event
        const most = Math.max(...counts)
        check('CF-LAN-2', most <= 5, () => `a bid of ${most} cards`)
        counts.forEach((count, seat) =>
          check(
            'CF-LAN-2',
            count <= sum(this.cards.hands[seat]),
            () => `seat ${seat} bids ${count}`
          )
        )
        const first = 'turn' in was.phase ? was.phase.turn.first : 0
        const total = was.players.length
        /** How many places after the last guide, or from the first player on. */
        const place = (seat: Seat) =>
          table.guide === null
            ? (seat - first + total) % total
            : (seat - table.guide - 1 + total) % total
        const [best] = was.players
          .filter(({ seat }) => counts[seat] === most)
          .sort((a, b) => a.public_points - b.public_points || place(a.seat) - place(b.seat))
        const due = most === 0 ? null : best.seat
        check('CF-LAN-3', guide === due, () => `seat ${guide} guides, not ${due}: ${counts}`)
        check('CF-LAN-3', sum(paid) === (due === null ? 0 : most), () => `pays ${show(paid)}`)
        if (guide !== null) {
          pay(guide, paid, 'CF-LAN-3')
          table.guide = guide
        }
        return
      }
      case 'caravan_led': {
        const table = this.table('lanterns')
        const phase = phaseOf(was)
        const { edge, corner, lantern, seat } = event
        const isLegal =
          phase?.type === 'march' &&
          phase.guide === seat &&
          phase.steps > 0 &&
          !phase.used.includes(edge) &&
          map.edges[edge].corners.includes(table.caravan)
        check('CF-LAN-4', isLegal, () => `seat ${seat} leads the caravan along edge ${edge}`)
        const to = otherEnd(map, edge, table.caravan)
        check('CF-LAN-4', corner === to, () => `it goes to ${corner}, not ${to}`)
        const owner = was.roads[edge]
        check('CF-LAN-5', lantern === owner, () => `a lantern for ${lantern}, not ${owner}`)
        if (owner !== null) table.lanterns[owner] += 1
        table.caravan = corner
        return
      }
      case 'caravan_camped': {
        const table = this.table('lanterns')
        const { caravan } = table
        check('CF-LAN-6', event.corner === caravan, () => `it camps on ${event.corner}`)
        const near = map.corners[caravan].neighbours
        const due = was.players.flatMap(({ seat }) => {
          const count = this.count(seat, [caravan], [2, 3]) + this.count(seat, near, [1, 1])
          return count > 0 ? [{ seat, count }] : []
        })
        const isRight = same(event.lanterns, due)
        check('CF-LAN-6', isRight, () => `${show(event.lanterns)}, not ${show(due)}`)
        for (const { seat, count } of due) table.lanterns[seat] += count
        return
      }
      case 'raider_landed':
        return this.land(event)
      case 'rider_recruited': {
        const table = this.table('coast_fires')
        const { seat, edge } = event
        this.isMine(seat, 'recruits')
        const mine = table.riders.filter(rider => rider.seat === seat).length
        const isLegal =
          mine < 3 &&
          !table.riders.some(rider => rider.edge === edge) &&
          this.count(seat, map.edges[edge].corners, [1, 1]) > 0
        check('CF-FIRE-4', isLegal, () => `seat ${seat} recruits on edge ${edge}`)
        pay(seat, cards({ wool: 1, ore: 1 }), 'CF-FIRE-4')
        table.riders.push({ edge, seat, rode: true })
        this.arrived = { seat, edge }
        return
      }
      case 'rider_rode': {
        const table = this.table('coast_fires')
        const { seat, origin, target } = event
        this.isMine(seat, 'rides')
        const rider = table.riders.find(({ edge }) => edge === origin)
        const isFree = !table.riders.some(({ edge }) => edge === target)
        const isLegal = rider?.seat === seat && !rider.rode && isFree && this.isNear(origin, target)
        check('CF-FIRE-5', isLegal, () => `seat ${seat} rides from ${origin} to ${target}`)
        table.riders = [
          ...table.riders.filter(({ edge }) => edge !== origin),
          { edge: target, seat, rode: true },
        ]
        this.arrived = { seat, edge: target }
        return
      }
      case 'raider_driven': {
        const table = this.table('coast_fires')
        const { seat, hex, raiders, resource, beacon } = event
        const isBeside = !!this.arrived && map.edges[this.arrived.edge].hexes.includes(hex)
        check('CF-FIRE-6', isBeside && table.raiders[hex] > 0, () => `a raider of hex ${hex}`)
        table.raiders[hex] -= 1
        check('CF-FIRE-6', raiders === table.raiders[hex], () => `${raiders} raiders are left`)
        const gain = yieldOf(was, hex)?.resource
        const due = gain && supply()[gain] > 0 ? gain : null
        check('CF-FIRE-6', resource === due, () => `gives ${resource}, not ${due}`)
        if (resource) take(seat, one(resource))
        check('CF-FIRE-7', beacon === (raiders === 0), () => `beacon ${beacon}, ${raiders} left`)
        if (beacon) table.beacons[hex] = seat
        this.driven.push(hex)
        return
      }
      case 'order_loaded': {
        const table = this.table('workshops')
        const { seat, order, opened, shuffled } = event
        const wagon = table.wagons[seat]
        this.isMine(seat, 'loads')
        const at = table.open.findIndex(open => same(open, order))
        const isLegal = at >= 0 && wagon.corner === workshopsOf(was)[order.origin]
        check('CF-SHOP-6', isLegal, () => `seat ${seat} loads ${show(order)}`)
        const room = wagon.level === 3 ? 2 : 1
        check('CF-SHOP-6', wagon.load.length < room, () => `the wagon carries ${show(wagon.load)}`)
        wagon.load.push(order)
        table.open = table.open.filter((_, index) => index !== at)
        if (opened) {
          table.open.push(opened)
          table.closed -= 1
        }
        if (shuffled) {
          const shops = workshopsOf(was).length
          const away = table.wagons.reduce((all, { load }) => all + load.length, 0)
          table.closed = shops * (shops - 1) - table.open.length - away
        }
        return
      }
      case 'wagon_drove': {
        const table = this.table('workshops')
        const { seat, edge, corner } = event
        const wagon = table.wagons[seat]
        this.isMine(seat, 'drives')
        const isAt = wagon.corner !== null && map.edges[edge].corners.includes(wagon.corner)
        check('CF-SHOP-4', isAt, () => `the wagon on ${wagon.corner} goes along edge ${edge}`)
        const owner = was.roads[edge]
        const price = table.paved.includes(edge) ? 1 : owner === null ? 3 : 2
        check('CF-SHOP-4', wagon.strength >= price, () => `${price} of ${wagon.strength} strength`)
        wagon.strength -= price
        wagon.corner = corner
        if (owner !== null && owner !== seat && !wagon.hosts.includes(owner))
          wagon.hosts.push(owner)
        this.isDriven = true
        return
      }
      case 'order_delivered': {
        const table = this.table('workshops')
        const { seat, order, coins, joined, hosts } = event
        const wagon = table.wagons[seat]
        const isThere = this.isDriven && wagon.corner === workshopsOf(was)[order.destination]
        const at = wagon.load.findIndex(one => same(one, order))
        check('CF-SHOP-7', isThere && at >= 0, () => `seat ${seat} delivers ${show(order)}`)
        wagon.load = wagon.load.filter((_, index) => index !== at)
        const due = payOf(was, order)
        check('CF-SHOP-2', coins === due, () => `${coins} coins, not ${due}`)
        this.earn(table.coins, seat, due)
        const isNew = !wagon.joined.some(pair => isSamePair(pair, order))
        check('CF-SHOP-7', joined === isNew, () => `joined ${joined}: ${show(wagon.joined)}`)
        if (isNew) wagon.joined.push(order)
        const paid = [...hosts].sort()
        const owed = [...wagon.hosts].sort()
        check('CF-SHOP-5', same(paid, owed), () => `pays ${paid}, not ${owed}`)
        for (const host of owed) this.earn(table.coins, host, 1)
        wagon.hosts = []
        return
      }
      case 'wagon_raised': {
        const wagon = this.table('workshops').wagons[event.seat]
        this.isMine(event.seat, 'raises the wagon')
        const isLegal = event.level === wagon.level + 1 && event.level <= 3
        check('CF-SHOP-8', isLegal, () => `from level ${wagon.level} to ${event.level}`)
        wagon.level = event.level
        return pay(event.seat, cards({ wood: 1, wool: 1, ore: 1 }), 'CF-SHOP-8')
      }
      case 'road_paved': {
        const table = this.table('workshops')
        const { seat, edge } = event
        this.isMine(seat, 'paves')
        const isLegal = was.roads[edge] === seat && !table.paved.includes(edge)
        check('CF-SHOP-8', isLegal, () => `seat ${seat} paves edge ${edge}`)
        table.paved.push(edge)
        return pay(seat, cards({ brick: 1 }), 'CF-SHOP-8')
      }
    }
  }
  private arrived: { seat: Seat; edge: number } | null = null
  private readonly driven: number[] = []
  private isMoved = false
  private isFavoured = false

  /** CF-FIRE-1, CF-FIRE-2 */
  private land(event: Extract<CaravanasEvent, { type: 'raider_landed' }>) {
    const { was, check, map, dice } = this
    const table = this.table('coast_fires')
    const { hex, raiders, beacon, lost } = event
    const isCoast = map.hexes[hex].corners.some(corner => map.corners[corner].hexes.length < 3)
    const isLand = was.board.hexes[hex].type !== 'desert'
    check('CF-FIRE-1', isCoast && isLand, () => `a boat lands on hex ${hex}`)
    const total = dice ? dice[0] + dice[1] : 0
    check('CF-FIRE-1', total <= 4 || total >= 10, () => `a boat after a ${total}`)
    this.isLanded = true
    const due: { seat: Seat; cards: ResourceCounts }[] = []
    if (table.beacons[hex] !== null) {
      check('CF-FIRE-2', beacon === table.beacons[hex], () => `beacon of ${beacon}`)
      table.beacons[hex] = null
    } else if (table.raiders[hex] < 2) table.raiders[hex] += 1
    else {
      table.raiders[hex] = 0
      for (const { seat } of was.players) {
        const hand = this.cards.hands[seat]
        if (sum(hand) === 0 || this.count(seat, map.hexes[hex].corners, [1, 1]) === 0) continue
        const most = Math.max(...RESOURCES.map(one => hand[one]))
        const taken = RESOURCES.find(one => hand[one] === most)!
        due.push({ seat, cards: cards({ [taken]: 1 }) })
      }
    }
    check(
      'CF-FIRE-2',
      raiders === table.raiders[hex],
      () => `${raiders}, not ${table.raiders[hex]}`
    )
    check('CF-FIRE-2', same(lost, due), () => `lost ${show(lost)}, not ${show(due)}`)
    for (const { seat, cards: gone } of due) this.cards.pay(seat, gone, 'CF-FIRE-2')
  }
  private isLanded = false

  /** CF-FIRE-5: up to 2 edges across country, or up to 5 where each has a road. */
  private isNear(origin: number, target: number): boolean {
    const { edges, corners } = this.map
    const within = (most: number, isWay: (edge: number) => boolean) => {
      let reached = new Set([origin])
      for (let step = 0; step < most; step++) {
        const next = [...reached].flatMap(edge =>
          edges[edge].corners.flatMap(corner => corners[corner].edges.filter(isWay))
        )
        reached = new Set([...reached, ...next])
      }
      return reached.has(target)
    }
    return within(2, () => true) || within(5, edge => this.was.roads[edge] !== null)
  }

  /** What must have happened after the last event, and the table of the engine against this one. */
  close = (is: PublicView, events: GameEvent[]) => {
    const { check, was, part, dice } = this
    if (is.phase.type === 'finished') return
    check('CF-INFO-2', is.robber === this.at, () => `the robber is on ${is.robber}, not ${this.at}`)
    const { table } = part
    if (this.isNewPart && this.isRoundStart) {
      if (table.type === 'fair') check('CF-FAIR-5', this.isMoved, () => 'the fair stays')
      if (table.type === 'lanterns')
        check('CF-LAN-2', phaseOf(is)?.type === 'bid', () => `${is.phase.type}, and no bid`)
    }
    const started = events.find(event => event.type === 'turn_started')
    if (table.type === 'duel' && started?.type === 'turn_started') {
      const [me, rival] = [started.seat, 1 - started.seat].map(at => was.players[at].public_points)
      const isDue = started.number > 2 && rival > me && partOf(was).table.type === 'duel'
      const isFull = tableOf(was, 'duel')!.favours[started.seat] === 5
      check('CF-DUEL-4', this.isFavoured === (isDue && !isFull), () => `points ${me} and ${rival}`)
    }
    if (dice) this.closeRoll(is, dice)
    if (this.arrived && table.type === 'coast_fires') {
      const before = tableOf(was, 'coast_fires')!.raiders
      const due = this.map.edges[this.arrived.edge].hexes.filter(hex => before[hex] > 0)
      check('CF-FIRE-6', same([...this.driven].sort(), due.sort()), () => `drives ${this.driven}`)
    }
    if (table.type === 'river_mills') {
      const count = (seat: Seat) => bridgesOf(is, seat)
      const { keeper } = tableOf(was, 'river_mills')!
      const best = is.players.reduce((top, { seat }) => (count(seat) > count(top) ? seat : top), 0)
      const due =
        count(best) >= 2 && (keeper === null || count(best) > count(keeper)) ? best : keeper
      check('CF-MILL-4', table.keeper === due, () => `the keeper is ${table.keeper}, not ${due}`)
    }
    const now = partOf(is)
    const compare = (what: string, right: unknown, said: unknown) =>
      check('CF-INFO-2', same(said, right), () => `${what}: ${show(said)}, not ${show(right)}`)
    compare('chronicles', part.chronicles, now.chronicles)
    compare('event', part.event, now.event)
    compare('variants', part.variants, now.variants)
    const sorted = (one: CaravanasView['table']): unknown => {
      const text = (value: unknown) => show(value)
      const inOrder = <T>(list: T[]) => [...list].sort((a, b) => (text(a) < text(b) ? -1 : 1))
      if (one.type === 'river_mills') return { ...one, mills: inOrder(one.mills) }
      if (one.type === 'coast_fires') return { ...one, riders: inOrder(one.riders) }
      if (one.type !== 'workshops') return one
      const pairs = (joined: Order[]) =>
        inOrder(joined.map(({ origin, destination }) => [origin, destination].sort()))
      const wagons = one.wagons.map(({ joined, ...wagon }) => ({
        ...wagon,
        hosts: inOrder(wagon.hosts),
        joined: pairs(joined),
      }))
      return { ...one, open: inOrder(one.open), paved: inOrder(one.paved), wagons }
    }
    compare('table', sorted(table), sorted(now.table))
  }

  /** What the game waits for after a roll (section 10). */
  private closeRoll(is: PublicView, [a, b]: [number, number]) {
    const { check, was, part, map } = this
    const { table } = part
    if (a + b === 7) return
    const isLow = a + b <= 4 || a + b >= 10
    if (table.type === 'coast_fires')
      check('CF-FIRE-1', this.isLanded === isLow, () => `a ${a + b}, landed: ${this.isLanded}`)
    const owed = was.players.map(({ seat }) => {
      // Who trails once the roll has produced: production changes no points.
      const isLast = part.event === 'open_hand' && trails(was, seat) ? 1 : 0
      if (table.type !== 'river_mills' || a !== b) return isLast
      const lakes = map.hexes.filter(
        ({ hex }) => was.board.hexes[hex].type === 'desert' && hex !== this.at
      )
      return isLast + lakes.reduce((all, { corners }) => all + this.count(seat, corners, [1, 2]), 0)
    })
    const due = owed.flatMap((count, seat) => (count > 0 ? [{ seat, count }] : []))
    const hasCards = sum(this.cards.supply()) > 0
    const canGrow =
      table.type === 'duel' &&
      a === b &&
      (roadPlaces(was, SETTLERS).length > 0 ||
        map.corners.some(
          ({ corner, edges }) =>
            isOpen(was, corner) && edges.some(edge => was.roads[edge] === SETTLERS)
        ))
    const phase = phaseOf(is)
    if (due.length > 0 && hasCards) {
      const said = phase?.type === 'gift' ? phase.owed : []
      check('CF-GIFT-1', same(said, due), () => `gifts for ${show(said)}, not ${show(due)}`)
    } else if (canGrow)
      check('CF-DUEL-3', phase?.type === 'settlers', () => `${is.phase.type} after doubles`)
    else check('R-TURN-3', is.phase.type === 'main', () => `${is.phase.type} after a roll`)
  }
}

export const caravanasRules: HouseRules = {
  goal: game => {
    const { table, variants } = partOf(game)
    return GOAL[table.type] + (variants.harbour_guild ? 1 : 0)
  },
  points: pointsOf,
  rates(game, seat) {
    const { event } = partOf(game)
    const mills = tableOf(game, 'river_mills')?.mills ?? []
    const hasMill = mills.some(corner => game.buildings[corner]?.seat === seat)
    const hasWind = event === 'fair_wind' && 'turn' in game.phase && game.phase.turn.active === seat
    return hasMill || hasWind ? [3] : []
  },
  mustAct(game) {
    const phase = phaseOf(game)
    switch (phase?.type) {
      case 'bid':
        return phase.bids.filter(({ placed }) => !placed).map(({ seat }) => seat)
      case 'march':
        return [phase.guide]
      case 'gift':
        return phase.owed.map(({ seat }) => seat)
      default:
        return 'turn' in game.phase ? [game.phase.turn.active] : []
    }
  },
  canPave: (game, edge) => !isRiver(game, edge),
  canSettle: (game, corner) => !tableOf(game, 'workshops') || !workshopsOf(game).includes(corner),
  isSafe: (game, seat) => partOf(game).variants.gentle_robber && trails(game, seat),
  judgeState: judgeTable,
  open: (was, hands, check) => new Book(was, hands, check),
}
