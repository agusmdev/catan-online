/**
 * contracts/murallas.md for the referee: every number and every rule of the expansion, worked out
 * again. It uses nothing of the engine and nothing of the app.
 */
import type { GameEvent, PublicView, ResourceCounts, Seat } from '../../../../src/types/play'
import {
  cards,
  countOf,
  GOODS,
  mapKinds,
  mapOf,
  NONE,
  plus,
  RESOURCES,
  sum,
  yieldOf,
  type CardKind,
} from '../board'
import { same, show, type Cards, type HouseRules, type Ledger, type Report } from '../referee'

export type MurallasView = Extract<NonNullable<PublicView['expansion']>, { type: 'murallas' }>
export type MurallasEvent = Extract<
  Extract<GameEvent, { type: 'expansion' }>['event'],
  { type: 'murallas' }
>['event']
export type Edict = Extract<MurallasEvent, { type: 'edict_proclaimed' }>['edict']
export type EdictName = Edict['type']
export type Quarter = keyof MurallasView['quarters']
type Good = (typeof GOODS)[number]

export const QUARTERS = ['works', 'fair', 'watch'] as const
/** R-QUART-2 */
const GOOD_OF: Record<Quarter, Good> = { works: 'tile', fair: 'ale', watch: 'steel' }
/** R-SHOP-1 */
const MADE_FROM = { tile: 'brick', ale: 'wheat', steel: 'ore' } as const
/** Section 8 */
export const EDICTS: Record<Quarter, EdictName[]> = {
  works: ['road_crew', 'masons', 'good_seam', 'full_kilns'],
  fair: ['market_day', 'toll', 'town_feast', 'caravan'],
  watch: ['alarm_bell', 'levy', 'ambush', 'scouts'],
}
const kindOf = (card: EdictName) => QUARTERS.find(kind => EDICTS[kind].includes(card))!
const COPIES = 3
const BANNERS = 3
const TOP_RANK = 3
/** R-RAID-1, R-RAID-3 */
const CAMPAIGNS = 9
export const ATTACK_DAY = 6
/** R-WALL-1, R-RUIN-3, R-BAN-2, R-BAN-3, R-MARK-1 */
export const PRICES = {
  wall: cards({ wood: 1, brick: 1, ore: 1 }),
  repair: cards({ brick: 1, wheat: 1, ore: 1 }),
  recruit: cards({ wool: 1, wheat: 1 }),
  march: cards({ wheat: 1 }),
  landmark: cards({ tile: 1, ale: 1, steel: 1 }),
}

export const partOf = ({ expansion }: PublicView): MurallasView => {
  if (expansion?.type !== 'murallas') throw new Error('a game without Murallas')
  return expansion
}
/** The board, and what the expansion has on it at some moment of a move. */
type Table = [game: PublicView, part: MurallasView]
const now = (game: PublicView): Table => [game, partOf(game)]
const isLarge = ({ players }: PublicView) => players.length > 4

export const isHome = ({ raid }: MurallasView) => raid.campaign > CAMPAIGNS
/** R-RAID-2 */
export const roundDays = (game: PublicView) => (isLarge(game) ? 2 : 1)
export const groundOf = (game: PublicView, corner: number) => mapOf(game).corners[corner].hexes
export const quartersOf = ({ quarters }: MurallasView, corner: number) =>
  QUARTERS.filter(kind => quarters[kind].includes(corner))
export const landmarkOf = ({ landmarks }: MurallasView, corner: number) =>
  QUARTERS.find(kind => landmarks[kind] === corner) ?? null

/** The corners of all cities, of one player or of everybody. A ruin is one too. */
export const citiesOf = ({ buildings }: PublicView, seat?: Seat) =>
  buildings.flatMap((one, corner) =>
    one?.piece === 'city' && (seat === undefined || one.seat === seat) ? [corner] : []
  )
const standingOf = ([game, { ruins }]: Table, seat?: Seat) =>
  citiesOf(game, seat).filter(corner => !ruins.includes(corner))
const hasQuarter = (table: Table, seat: Seat, kind: Quarter) =>
  standingOf(table, seat).some(corner => table[1].quarters[kind].includes(corner))
const isBeside = (game: PublicView, seat: Seat, hex: number) =>
  mapOf(game).hexes[hex].corners.some(corner => game.buildings[corner]?.seat === seat)
const splendour = (part: MurallasView, corner: number) =>
  quartersOf(part, corner).length + (landmarkOf(part, corner) ? 2 : 0)
/** The opponents of a player, clockwise. */
const others = ({ players: { length } }: PublicView, seat: Seat) =>
  Array.from({ length: length - 1 }, (_, step) => (seat + step + 1) % length)

/** What a player has beside the base game, for their plate and for the results. */
export const countsOf = (table: Table, seat: Seat) => {
  const standing = standingOf(table, seat)
  return {
    laurels: table[1].laurels[seat],
    landmarks: standing.filter(corner => landmarkOf(table[1], corner)).length,
    thriving: standing.filter(corner => quartersOf(table[1], corner).length === 3).length,
    ruins: citiesOf(table[0], seat).length - standing.length,
  }
}
/** R-MWIN-1 */
const extraPoints = (table: Table, seat: Seat) => {
  const { laurels, landmarks, thriving, ruins } = countsOf(table, seat)
  return 3 * laurels + 2 * landmarks + thriving - ruins
}
/** R-MWIN-2, R-MWIN-3 */
const goalOf = (part: MurallasView, points: number[]) =>
  isHome(part) ? Math.min(13, Math.max(...points)) : 13

/** R-SHOP-1, R-QUART-3 */
export const makePrice = (part: MurallasView, corner: number, good: Good) =>
  cards({ [MADE_FROM[good]]: 1, ...(!part.quarters.works.includes(corner) && { wood: 1 }) })
/** R-QUART-2, R-CARD-2 */
export const quarterPrice = (part: MurallasView, corner: number, kind: Quarter) =>
  part.turn.masons ? NONE : cards({ [GOOD_OF[kind]]: [1, 1, 2][quartersOf(part, corner).length] })
/** R-EDICT-2 */
function edictPrice(table: Table, seat: Seat, card: EdictName): ResourceCounts {
  const kind = kindOf(card)
  const price =
    (card === 'full_kilns' || card === 'alarm_bell' ? 0 : 1) +
    (hasQuarter(table, seat, kind) ? 0 : 1)
  return price ? cards({ [GOOD_OF[kind]]: price }) : NONE
}
/** The goods that the ground of a city gives. */
const goodsAt = (game: PublicView, corner: number) => {
  const near = groundOf(game, corner).map(hex => yieldOf(game, hex)?.resource)
  return GOODS.filter(good => near.includes(MADE_FROM[good]))
}

/** The raid against the city it has named: R-RAID-4 to R-RAID-6. */
export function siegeOf([game, part]: Table) {
  const { target, attacks, ambushed } = part.raid
  const strength = Math.min(9, 6 + 2 * attacks) - (ambushed ? 2 : 0)
  if (target === null) return { strength, defence: null, owner: null, laurel: null }
  const owner = game.buildings[target]!.seat
  const ground = groundOf(game, target)
  const ranks = (seat: Seat) =>
    part.banners
      .filter(one => one.seat === seat && ground.includes(one.hex))
      .reduce((all, { rank }) => all + rank, 0)
  const rivals = others(game, owner)
  const alone =
    ranks(owner) +
    (part.walls.includes(target) ? 3 : 0) +
    (part.quarters.watch.includes(target) ? 1 : 0)
  const defence = rivals.reduce((all, seat) => all + ranks(seat), alone)
  const most = Math.max(...rivals.map(ranks))
  const saver = alone >= strength ? owner : rivals.find(seat => ranks(seat) === most)!
  return { strength, defence, owner, laurel: defence >= strength ? saver : null }
}

function judgeTable(game: PublicView, check: Report) {
  const part = partOf(game)
  const { raid, banners, walls, ruins, quarters, landmarks, board, proclaimed } = part
  const standing = standingOf([game, part])
  const cities = citiesOf(game)
  for (const kind of QUARTERS) {
    check('INV-M2', kindOf(board[kind]) === kind, () => `${board[kind]} lies open for ${kind}`)
    for (const card of EDICTS[kind]) {
      const copies = proclaimed[card] + (board[kind] === card ? 1 : 0)
      check('INV-M2', copies <= COPIES, () => `${copies} copies of ${card}`)
    }
    const at = landmarks[kind]
    const isRight = at === null || (cities.includes(at) && quarters[kind].includes(at))
    check('INV-M4', isRight, () => `the landmark of ${kind} on corner ${at}`)
    const isBuilt = quarters[kind].every(corner => cities.includes(corner))
    check('INV-M4', isBuilt, () => `quarters ${kind} on ${quarters[kind]}`)
  }
  const crowned = Object.values(landmarks).filter(at => at !== null)
  check('INV-M4', new Set(crowned).size === crowned.length, () => `landmarks on ${crowned}`)
  check(
    'INV-M4',
    walls.every(at => standing.includes(at)),
    () => `walls on ${walls}`
  )
  check(
    'R-RUIN-1',
    ruins.every(at => cities.includes(at)),
    () => `ruins on ${ruins}`
  )

  const places = new Set(banners.map(({ hex, seat }) => `${hex} ${seat}`))
  check('INV-M3', places.size === banners.length, () => 'two banners of a player on one hex')
  for (const { seat } of game.players) {
    const count = banners.filter(one => one.seat === seat).length
    check('INV-M3', count <= BANNERS, () => `seat ${seat} has ${count} banners`)
  }
  check(
    'R-BAN-4',
    banners.every(({ hex }) => hex !== game.robber),
    () => 'one is with the robber'
  )

  const isNamed = raid.target === null || standing.includes(raid.target)
  check('INV-M5', isNamed && raid.day < ATTACK_DAY, () => show(raid))
  const { strength, defence } = siegeOf([game, part])
  check('R-RAID-4', raid.strength === strength, () => `strength ${raid.strength}, not ${strength}`)
  check('R-RAID-5', raid.defence === defence, () => `defence ${raid.defence}, not ${defence}`)
  const points = game.players.map(one => one.public_points)
  const goal = goalOf(part, points)
  check('R-MWIN-3', part.points_to_win === goal, () => `${part.points_to_win} win, not ${goal}`)
}

/** The lists of corners are ascending. */
const insert = (list: number[], corner: number) => {
  list.push(corner)
  list.sort((a, b) => a - b)
}

const inOrder = (banners: MurallasView['banners']) =>
  banners.sort((a, b) => a.hex - b.hex || a.seat - b.seat)

/** What Murallas has on the table, moved on by the events of one move and by nothing else. */
class Book implements Ledger {
  private readonly part: MurallasView
  private at: number
  private readonly active: Seat | null
  /** Days that the round and a 7 move the raid, and how many it moved. */
  private due = 0
  private moved = 0
  private edict: Edict | null = null
  /** Events that must still come, in this order. New edicts open before the last one of a campaign. */
  private readonly expected: MurallasEvent[] = []
  private readonly tolled: Seat[] = []
  private hasToll = false
  /** How many edicts must open now. */
  private opening = 0
  private isOver = false

  constructor(
    private readonly was: PublicView,
    private readonly cards: Cards,
    private readonly check: Report
  ) {
    this.part = structuredClone(partOf(was))
    this.at = was.robber
    this.active = 'turn' in was.phase ? was.phase.turn.active : null
  }

  private get table(): Table {
    return [this.was, this.part]
  }

  robber = () => this.at

  gives = (hex: number, _seat: Seat, isCity: boolean, corner: number): number => {
    if (hex === this.at) return 0
    return isCity && !this.part.ruins.includes(corner) ? 2 : 1
  }

  /** R-CARD-6: the theft of `toll` is not the robber's. Null when this move has none. */
  robs = (victim: Seat): boolean | null => (this.hasToll ? this.tolled.shift() === victim : null)

  hear = (event: GameEvent) => {
    const { part, was, check } = this
    switch (event.type) {
      case 'expansion':
        if (event.event.type === 'murallas') this.own(event.event.event)
        return
      case 'robber_moved':
        this.at = event.hex
        return check(
          'R-BAN-4',
          murallasRules.canRob!(was, event.hex),
          () => `the robber comes to the banners on hex ${event.hex}`
        )
      case 'dice_rolled':
        if (event.dice[0] + event.dice[1] === 7 && !isHome(part)) this.due += 1
        return
      case 'supply_traded':
        part.turn.market_day = false
        return
      case 'turn_started': {
        part.turn = {
          worked: [],
          proclaimed: false,
          road_crew: false,
          masons: false,
          market_day: false,
          free_marches: 0,
        }
        // The second part of a paired turn starts no round (R-RAID-2).
        const isWhole = !isLarge(was) || event.number % 2 === 1
        const first = 'turn' in was.phase ? was.phase.turn.first : null
        if (event.number > 1 && isWhole && event.seat === first && !isHome(part))
          this.due += roundDays(was)
      }
    }
  }

  /** The own standing city that a move is about. */
  private city(seat: Seat, corner: number, rule: string) {
    this.mine(seat, `builds on corner ${corner}`)
    const isOwn = standingOf(this.table, seat).includes(corner)
    this.check(rule, isOwn, () => `corner ${corner} is no standing city of seat ${seat}`)
  }
  private mine(seat: Seat, what: string) {
    this.check('R-TURN-6', seat === this.active, () => `seat ${seat} ${what}, not ${this.active}`)
  }
  private bannerAt = (hex: number, seat: Seat) =>
    this.part.banners.find(one => one.hex === hex && one.seat === seat)
  /** R-BAN-1 */
  private isFree = (hex: number, seat: Seat) => hex !== this.at && !this.bannerAt(hex, seat)

  private own(event: MurallasEvent) {
    const { part, was, check } = this
    const { pay, take, supply } = this.cards
    const { turn, raid } = part
    const next = event.type === 'edict_opened' ? undefined : this.expected.shift()
    if (next) check('R-RAID-6', same(event, next), () => `${show(event)}, not ${show(next)}`)
    switch (event.type) {
      case 'good_made': {
        const { seat, corner, good } = event
        this.city(seat, corner, 'R-SHOP-1')
        const isReady = goodsAt(was, corner).includes(good) && !turn.worked.includes(corner)
        check('R-SHOP-1', isReady, () => `corner ${corner} makes ${good}`)
        check('R-SHOP-2', countOf(supply(), good) > 0, () => `no ${good} in the supply`)
        pay(seat, makePrice(part, corner, good), 'R-SHOP-1')
        take(seat, cards({ [good]: 1 }))
        return insert(turn.worked, corner)
      }
      case 'quarter_opened': {
        const { seat, corner, quarter } = event
        this.city(seat, corner, 'R-QUART-1')
        const isNew = !part.quarters[quarter].includes(corner)
        check('R-QUART-1', isNew, () => `a second ${quarter} on corner ${corner}`)
        pay(seat, quarterPrice(part, corner, quarter), 'R-QUART-2')
        turn.masons = false
        return insert(part.quarters[quarter], corner)
      }
      case 'landmark_built': {
        const { seat, corner, quarter } = event
        this.city(seat, corner, 'R-MARK-1')
        const isLegal =
          part.landmarks[quarter] === null &&
          part.quarters[quarter].includes(corner) &&
          landmarkOf(part, corner) === null
        check('R-MARK-1', isLegal, () => `the landmark of ${quarter} on corner ${corner}`)
        pay(seat, PRICES.landmark, 'R-MARK-1')
        part.landmarks[quarter] = corner
        return
      }
      case 'wall_built':
        this.city(event.seat, event.corner, 'R-WALL-1')
        check('R-WALL-1', !part.walls.includes(event.corner), () => `two walls on ${event.corner}`)
        pay(event.seat, PRICES.wall, 'R-WALL-1')
        return insert(part.walls, event.corner)
      case 'city_repaired': {
        const { seat, corner } = event
        this.mine(seat, 'repairs')
        const isRuin = part.ruins.includes(corner) && was.buildings[corner]?.seat === seat
        check('R-RUIN-3', isRuin, () => `corner ${corner} is no ruin of seat ${seat}`)
        pay(seat, PRICES.repair, 'R-RUIN-3')
        part.ruins = part.ruins.filter(ruin => ruin !== corner)
        return
      }
      case 'banner_recruited': {
        const { seat, hex, rank } = event
        this.mine(seat, 'recruits')
        const isLegal = isBeside(was, seat, hex) && this.isFree(hex, seat)
        check('R-BAN-2', isLegal, () => `seat ${seat} recruits on hex ${hex}`)
        const isWatched = standingOf(this.table, seat).some(
          corner => part.quarters.watch.includes(corner) && groundOf(was, corner).includes(hex)
        )
        check('R-BAN-2', rank === (isWatched ? 2 : 1), () => `rank ${rank} on hex ${hex}`)
        const { edict } = this
        if (edict?.type !== 'levy') pay(seat, PRICES.recruit, 'R-BAN-2')
        else check('R-CARD-10', edict.hex === hex, () => `it comes to ${hex}, not ${edict.hex}`)
        part.banners.push({ hex, seat, rank })
        return
      }
      case 'banner_marched': {
        const { seat, origin, to } = event
        this.mine(seat, 'marches')
        const banner = this.bannerAt(origin, seat)
        const isLegal = !!banner && this.isFree(to, seat) && this.isNear(origin, to)
        check('R-BAN-3', isLegal, () => `seat ${seat} marches from ${origin} to ${to}`)
        if (turn.free_marches > 0) turn.free_marches -= 1
        else pay(seat, PRICES.march, 'R-BAN-3')
        if (banner) banner.hex = to
        return
      }
      case 'edict_proclaimed':
        return this.proclaim(event.seat, event.edict)
      case 'cards_taken':
        check('R-EDICT-6', !!next, () => `cards that no edict gives: ${show(event)}`)
        return take(event.seat, event.cards)
      case 'edict_opened': {
        const kind = kindOf(event.card)
        this.opening -= 1
        const isTime = this.opening >= 0 && this.expected.length === (this.isOver ? 1 : 0)
        check('R-EDICT-3', isTime, () => `${event.card} opens now`)
        part.proclaimed[part.board[kind]] += 1
        const gone = EDICTS[kind].reduce((all, card) => all + part.proclaimed[card], 0)
        if (gone === COPIES * EDICTS[kind].length)
          for (const card of EDICTS[kind]) part.proclaimed[card] = 0
        const isLeft = part.proclaimed[event.card] < COPIES
        check('R-EDICT-3', isLeft, () => `a fourth copy of ${event.card}`)
        part.board[kind] = event.card
        return
      }
      case 'raid_moved': {
        const { edict } = this
        const steps = edict?.type === 'scouts' ? (edict.way === 'back' ? -1 : 1) * edict.days : null
        const day =
          steps === null ? raid.day + 1 : Math.max(0, Math.min(ATTACK_DAY - 1, raid.day + steps))
        const isRight = event.origin === raid.day && event.day === day
        check('R-RAID-2', isRight, () => `${show(event)}, not from ${raid.day} to ${day}`)
        if (steps === null) this.moved += 1
        raid.day = event.day
        if (raid.day === ATTACK_DAY) this.endCampaign()
        return
      }
      case 'raid_attacked':
      case 'raid_ended':
      case 'campaign_started':
        return check('R-RAID-3', !!next, () => `${event.type} on day ${raid.day}`)
      case 'laurel_won':
      case 'city_ruined':
      case 'banner_rose':
      case 'banner_lost':
        return check('R-RAID-6', !!next, () => `${show(event)} without an attack`)
    }
  }

  /** Two steps over land at most: what stands between does not matter. */
  private isNear(origin: number, to: number): boolean {
    const { hexes, edges } = mapOf(this.was)
    const beside = (hex: number) => hexes[hex].edges.flatMap(edge => edges[edge].hexes)
    return beside(origin).some(hex => hex === to || beside(hex).includes(to))
  }

  /** The end of a campaign: what must happen now, by R-RAID-3 to R-RAID-8. */
  private endCampaign() {
    const { part, was, expected } = this
    const { raid } = part
    const corner = raid.target
    const { strength, defence, owner: seat, laurel } = siegeOf(this.table)
    if (corner !== null && seat !== null && defence !== null) {
      const held = laurel !== null
      expected.push({ type: 'raid_attacked', seat, corner, strength, defence, held })
      raid.attacks += 1
      const ground = groundOf(was, corner)
      const here = inOrder(part.banners).filter(({ hex }) => ground.includes(hex))
      if (held) {
        part.laurels[laurel] += 1
        expected.push({ type: 'laurel_won', seat: laurel })
        for (const banner of here.filter(({ rank }) => rank < TOP_RANK)) {
          banner.rank += 1
          const { seat: owner, hex, rank } = banner
          expected.push({ type: 'banner_rose', seat: owner, hex, rank })
        }
      } else {
        insert(part.ruins, corner)
        part.walls = part.walls.filter(at => at !== corner)
        part.banners = part.banners.filter(banner => !here.includes(banner))
        expected.push({ type: 'city_ruined', seat, corner })
        for (const { seat: owner, hex } of here)
          expected.push({ type: 'banner_lost', seat: owner, hex })
      }
    }
    this.opening = QUARTERS.length
    this.isOver = true
    const campaign = raid.campaign + 1
    Object.assign(raid, { campaign, day: 0, ambushed: false, scouted: false })
    raid.target = isHome(part) ? null : this.named(corner)
    if (isHome(part)) {
      this.due = this.moved
      expected.push({ type: 'raid_ended', points_to_win: goalOf(part, this.points()) })
    } else expected.push({ type: 'campaign_started', campaign, target: raid.target })
  }

  /** Public points as they are now, in the middle of a move. */
  private points = () =>
    this.was.players.map(
      ({ seat, public_points }) =>
        public_points - extraPoints(now(this.was), seat) + extraPoints(this.table, seat)
    )

  /** R-RAID-8: whom it names. */
  private named(attacked: number | null): number | null {
    const standing = standingOf(this.table)
    const free = standing.filter(corner => corner !== attacked)
    const points = this.points()
    const worth = (corner: number) =>
      splendour(this.part, corner) * 100 + points[this.was.buildings[corner]!.seat]
    const [best] = (free.length > 0 ? free : standing).sort((a, b) => worth(b) - worth(a) || a - b)
    return best ?? null
  }

  private proclaim(seat: Seat, edict: Edict) {
    const { part, was, check, table } = this
    const { turn, raid } = part
    const { hands, pay, supply } = this.cards
    this.edict = edict
    this.opening = 1
    this.mine(seat, `proclaims ${edict.type}`)
    check('R-EDICT-2', !turn.proclaimed, () => `seat ${seat} proclaims a second edict`)
    const isOpen = part.board[kindOf(edict.type)] === edict.type
    check('R-EDICT-1', isOpen, () => `${edict.type} is not open`)
    pay(seat, edictPrice(table, seat, edict.type), 'R-EDICT-2')
    turn.proclaimed = true
    const works = (isRight: boolean) =>
      check('R-EDICT-5', isRight, () => `${show(edict)} does nothing`)
    const left = supply()
    /** R-EDICT-6 */
    const gives = (to: Seat, wanted: ResourceCounts) => {
      const gain = mapKinds(kind => Math.min(countOf(wanted, kind), countOf(left, kind)))
      if (sum(gain) === 0) return
      for (const kind of Object.keys(gain) as CardKind[])
        left[kind] = countOf(left, kind) - countOf(gain, kind)
      this.expected.push({ type: 'cards_taken', seat: to, cards: gain })
    }
    switch (edict.type) {
      case 'road_crew':
        works(!turn.road_crew && was.players[seat].roads_left > 0)
        turn.road_crew = true
        return
      case 'masons':
        works(!turn.masons)
        turn.masons = true
        return
      case 'good_seam': {
        const { hex } = edict
        const found = yieldOf(was, hex)
        const isLegal = !!found && hex !== this.at && isBeside(was, seat, hex)
        check('R-CARD-3', isLegal, () => `a seam on hex ${hex}`)
        const count = mapOf(was).hexes[hex].corners.reduce((all, corner) => {
          const one = was.buildings[corner]
          return (
            all + (one?.seat === seat ? this.gives(hex, seat, one.piece === 'city', corner) : 0)
          )
        }, 0)
        if (found) gives(seat, cards({ [found.resource]: count }))
        return works(this.expected.length > 0)
      }
      case 'full_kilns':
        works(turn.worked.length > 0)
        turn.worked = []
        return
      case 'market_day':
        works(!turn.market_day)
        turn.market_day = true
        return
      case 'toll':
        this.hasToll = true
        for (const other of others(was, seat)) {
          const isReached = part.banners.some(
            banner => banner.seat === seat && isBeside(was, other, banner.hex)
          )
          if (isReached && sum(hands[other]) > 0) this.tolled.push(other)
        }
        return works(this.tolled.length > 0)
      case 'town_feast':
        gives(
          seat,
          edict.cards.reduce((all, good) => plus(all, cards({ [good]: 1 })), NONE)
        )
        for (const other of others(was, seat))
          if (standingOf(table, other).length > 0) gives(other, cards({ ale: 1 }))
        return works(this.expected.length > 0)
      case 'caravan': {
        const near = standingOf(table, seat).flatMap(corner =>
          groundOf(was, corner).map(hex => yieldOf(was, hex)?.resource)
        )
        gives(seat, cards(Object.fromEntries(RESOURCES.map(one => [one, +near.includes(one)]))))
        return works(this.expected.length > 0)
      }
      case 'alarm_bell':
        works(part.banners.some(banner => banner.seat === seat))
        turn.free_marches = 3
        return
      case 'levy':
        return
      case 'ambush':
        works(!raid.ambushed && raid.target !== null)
        raid.ambushed = true
        return
      case 'scouts': {
        const end = edict.way === 'back' ? 0 : ATTACK_DAY - 1
        works(!raid.scouted && !isHome(part) && raid.day !== end)
        raid.scouted = true
      }
    }
  }

  close = (is: PublicView) => {
    const { check, part } = this
    check('R-RAID-2', this.moved === this.due, () => `${this.moved} days, not ${this.due}`)
    check('R-EDICT-3', this.opening === 0, () => `${this.opening} edicts still to open`)
    const missing = [...this.expected, ...this.tolled.map(seat => `a toll of seat ${seat}`)]
    check('O-MMOVE-2', missing.length === 0, () => `never happened: ${show(missing)}`)
    check('R-BAN-4', is.robber === this.at, () => `the robber is on ${is.robber}, not ${this.at}`)
    inOrder(part.banners)
    const { strength, defence } = siegeOf([is, part])
    Object.assign(part.raid, { strength, defence })
    part.points_to_win = partOf(is).points_to_win
    for (const key of Object.keys(part) as (keyof MurallasView)[]) {
      const [said, right] = [partOf(is)[key], part[key]]
      check('O-MVIEW-1', same(said, right), () => `${key}: ${show(said)}, not ${show(right)}`)
    }
  }
}

export const murallasRules: HouseRules = {
  // R-MUR-3
  goods: game => (isLarge(game) ? 20 : 14),
  goal: game => {
    const points = game.players.map(one => one.public_points)
    return goalOf(partOf(game), points)
  },
  points: (game, seat) => extraPoints(now(game), seat),
  /** R-QUART-3 */
  rates: (game, seat, kind) => {
    if (!hasQuarter(now(game), seat, 'fair')) return []
    return GOODS.some(good => good === kind) ? [3, 2] : [3]
  },
  /** R-CARD-1 */
  roadPrice: game => (partOf(game).turn.road_crew ? cards({ wood: 1 }) : null),
  /** R-CARD-5 */
  tradeGives: (game, kind) =>
    partOf(game).turn.market_day && game.supply[kind] === 'two_or_more' ? 2 : 1,
  // It has no phase of its own (O-MTIME-1).
  mustAct: game => ('turn' in game.phase ? [game.phase.turn.active] : []),
  canPave: () => true,
  canSettle: () => true,
  canRob: (game, hex) => partOf(game).banners.every(banner => banner.hex !== hex),
  isSafe: () => false,
  judgeState: judgeTable,
  open: (was, hands, check) => new Book(was, hands, check),
}
