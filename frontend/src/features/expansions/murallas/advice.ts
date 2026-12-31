/**
 * What the reader can do about the siege. Each sentence that comes from here is worked out from the
 * view, with the sums of R-RAID-5 and R-RAID-6: nothing is promised that the rules would not give.
 */
import { missingFrom, totalOf } from '@/features/game/hand/resources'
import { isPartnerPart } from '@/features/game/status/partner'
import type { PublicView, ResourceCounts, Seat } from '@/lib/engine/contract'
import {
  bannersOf,
  costOf,
  edictCost,
  GOOD_OF,
  isTurnOf,
  marchCost,
  murallasOf,
  quarterCost,
  roundDays,
  siegeOf,
  startRank,
  type Siege,
} from './facts'
import { RULES } from './rules'

/** `banner` is one that stands elsewhere, `recruit` a new one, and `banners` more than one. */
export interface Way {
  type: 'wall' | 'watch' | 'banner' | 'recruit' | 'banners' | 'ambush'
  /** What it adds to the defence, or takes from the strength. */
  value: number
}
/** One of these ways is enough, or all of them together are. */
interface Ways {
  ways: Way[]
  isAll: boolean
}
export type Advice =
  /** The own city falls, and this holds it. `wins`: without the help of others, so the laurel is theirs. */
  | ({ type: 'save'; missing: number; wins: boolean } & Ways)
  /** The own city falls, also with all that the player could add. */
  | { type: 'ask_help'; missing: number; most: number }
  /** Others hold the own city: so much more, and the laurel stays at home. */
  | ({ type: 'keep_laurel'; missing: number } & Ways)
  /** A rival's city: with so many more ranks there the laurel is the reader's. */
  | { type: 'take_laurel'; ranks: number; hasSome: boolean }
  | { type: 'too_far'; ranks: number; most: number }
  /** The owner alone is enough, so nobody else gets a laurel. */
  | { type: 'no_need'; owner: Seat }

interface Fresh {
  rank: number
  isNew: boolean
}

/** The banners that the player could still bring to the ground, the strongest first (R-BAN-1 to 3). */
function couldBring(view: PublicView, me: Seat, ground: readonly number[]): Fresh[] {
  const own = bannersOf(view, me)
  const isFree = (hex: number) => hex !== view.robber && !own.some(banner => banner.hex === hex)
  const away = own.filter(({ hex }) => !ground.includes(hex))
  const starts = view.board.hexes.flatMap((_, hex) =>
    isFree(hex) ? (startRank(view, me, hex) ?? []) : []
  )
  const reserve = starts.length > 0 ? RULES.banners - own.length : 0
  return [
    ...away.map(({ rank }) => ({ rank, isNew: false })),
    ...Array.from({ length: reserve }, () => ({ rank: Math.max(...starts), isNew: true })),
  ]
    .sort((a, b) => b.rank - a.rank)
    .slice(0, ground.filter(isFree).length)
}

const sumOf = (all: readonly { rank: number }[]) => all.reduce((sum, { rank }) => sum + rank, 0)

/** All that the owner could add, what they can pay first. */
function ownWays(view: PublicView, me: Seat, { city, ground }: Siege, hand?: ResourceCounts) {
  const all = murallasOf(view)
  const fresh = couldBring(view, me, ground)
  const isPayable = (cost: ResourceCounts) => !hand || totalOf(missingFrom(hand, cost)) === 0
  const found: (Way & { canPay: boolean })[] = []
  if (!city.hasWall) {
    found.push({ type: 'wall', value: RULES.wallDefence, canPay: isPayable(costOf('wall')) })
  }
  if (fresh.length > 0) {
    const [{ rank, isNew }] = fresh
    const cost = isNew ? costOf('recruit') : marchCost(view)
    found.push({ type: isNew ? 'recruit' : 'banner', value: rank, canPay: isPayable(cost) })
  }
  if (!city.quarters.includes('watch')) {
    const cost = quarterCost(view, city, 'watch')
    found.push({ type: 'watch', value: RULES.watchDefence, canPay: isPayable(cost) })
  }
  const hasProclaimed = isTurnOf(view, me) && all?.turn.proclaimed
  if (all?.board.watch === 'ambush' && !all.raid.ambushed && !hasProclaimed) {
    const steel = edictCost(view, me, 'ambush')
    const canPay = !hand || (hand[GOOD_OF.watch] ?? 0) >= steel
    found.push({ type: 'ambush', value: RULES.ambush, canPay })
  }
  found.sort((a, b) => Number(b.canPay) - Number(a.canPay))
  return { found: found.map(({ type, value }): Way => ({ type, value })), banners: sumOf(fresh) }
}

const valueOf = (ways: readonly Way[]) => ways.reduce((total, { value }) => total + value, 0)

/** The fewest of these that are enough together, or null. */
function fewest(missing: number, found: readonly Way[]): Way[] | null {
  if (valueOf(found) < missing) return null
  const ways = [...found].sort((a, b) => b.value - a.value)
  for (const way of [...ways].reverse()) {
    if (valueOf(ways) - way.value >= missing) ways.splice(ways.indexOf(way), 1)
  }
  return ways
}

/** The shortest answers: two ways that are enough alone, or some that are enough together. */
function waysTo(missing: number, found: readonly Way[], banners: number): Ways | null {
  const enough = found.filter(({ value }) => value >= missing)
  if (enough.length > 0) return { ways: enough.slice(0, 2), isAll: false }
  const withMore = found.map(
    (way): Way =>
      way.type === 'banner' || way.type === 'recruit' ? { type: 'banners', value: banners } : way
  )
  const ways = fewest(missing, found) ?? fewest(missing, withMore)
  return ways && { ways, isAll: true }
}

/** For the owner of the named city. */
function forOwner(view: PublicView, me: Seat, siege: Siege, hand?: ResourceCounts): Advice | null {
  const { strength, defence, alone, holds, laurel } = siege
  if (laurel === me) return null
  const missing = strength - (holds ? alone : defence)
  const { found, banners } = ownWays(view, me, siege, hand)
  const ways = waysTo(missing, found, banners)
  if (ways && holds) return { type: 'keep_laurel', missing, ...ways }
  if (ways) {
    if (ways.isAll) {
      return { type: 'save', missing, wins: alone + valueOf(ways.ways) >= strength, ...ways }
    }
    // What wins the laurel too comes before what only saves the city.
    const winning = ways.ways.filter(({ value }) => alone + value >= strength)
    const wins = winning.length > 0
    return { type: 'save', missing, wins, isAll: false, ways: wins ? winning : ways.ways }
  }
  if (holds) return null
  const others = found.filter(({ type }) => type !== 'banner' && type !== 'recruit')
  const most = banners + valueOf(others)
  return { type: 'ask_help', missing, most }
}

/** For somebody else: among equals the first one clockwise from the owner wins (R-RAID-6). */
function forRival(view: PublicView, me: Seat, siege: Siege): Advice | null {
  const { city, strength, defence, alone, laurel, ground, shares } = siege
  if (laurel === me) return null
  if (alone >= strength) return { type: 'no_need', owner: city.seat }
  const count = view.players.length
  const order = (seat: Seat) => (seat - city.seat + count) % count
  const mine = shares.find(({ seat }) => seat === me)?.ranks ?? 0
  const toLead = shares
    .filter(({ seat }) => seat !== me && seat !== city.seat)
    .map(({ seat, ranks }) => ranks + (order(seat) < order(me) ? 1 : 0))
  const ranks = Math.max(1, strength - defence, ...toLead.map(needed => needed - mine))
  const most = sumOf(couldBring(view, me, ground))
  return most >= ranks
    ? { type: 'take_laurel', ranks, hasSome: mine > 0 }
    : { type: 'too_far', ranks, most }
}

/** Whether the player has a part of a turn before the attack that the next round may bring (R-RAID-2). */
function canStillAct(view: PublicView, me: Seat): boolean {
  const day = murallasOf(view)?.raid.day ?? 0
  if (RULES.attackDay - day > roundDays(view) || !('turn' in view.phase)) return true
  const { number, first } = view.phase.turn
  const count = view.players.length
  const place = (me - first + count) % count
  const isPaired = count > 4
  const now = (isPaired ? Math.floor((number - 1) / 2) : number - 1) % count
  const isPartner = isPartnerPart(view)
  return Array.from({ length: count - now }, (_, index) => now + index).some(
    turn =>
      (turn === place && !(turn === now && isPartner)) || (isPaired && (turn + 3) % count === place)
  )
}

/** What this reader can do about the siege, or null when there is nothing to do or to say. */
export function adviceOf(view: PublicView, me: Seat | null, hand?: ResourceCounts): Advice | null {
  const siege = me === null || view.phase.type === 'finished' ? null : siegeOf(view)
  if (me === null || !siege || !canStillAct(view, me)) return null
  return siege.city.seat === me ? forOwner(view, me, siege, hand) : forRival(view, me, siege)
}
