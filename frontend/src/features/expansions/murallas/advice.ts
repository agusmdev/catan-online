/**
 * What the reader can do about the siege. Each sentence that comes from here is worked out from the
 * view, with the sums of R-RAID-5 and R-RAID-6: nothing is promised that the rules would not give.
 * Only in their last part of a turn before the attack is it known what the reader can still do: what
 * these cards pay and how far the banners walk. Before that a sentence says what it takes, and no more.
 */
import { layoutOf } from '@/features/board/geometry'
import { missingFrom, totalOf } from '@/features/game/hand/resources'
import { isPartnerPart } from '@/features/game/status/partner'
import type { Hex, PublicView, ResourceCounts, Seat } from '@/lib/engine/contract'
import {
  bannersOf,
  costOf,
  edictCost,
  GOOD_OF,
  isOver,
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
  /** The own city falls, also with all that the player could add. `most`: what they can add now. */
  | { type: 'ask_help'; missing: number; most?: number }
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

/** The banners that would have room on the ground some day, the strongest first (R-BAN-1, R-BAN-2). */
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

/**
 * The most ranks that could join on the ground before this attack, with all the time and cards. The hex
 * of the robber does not count: nobody knows whether he leaves it in time.
 */
function roomFor(view: PublicView, me: Seat, ground: readonly Hex[]): number {
  const own = bannersOf(view, me)
  const isOn = (hex: Hex) => own.some(banner => banner.hex === hex)
  // No banner rises before the city has held, and a new one begins with rank 2 at best (R-BAN-2, R-BAN-6).
  const ranks = [
    ...own.filter(({ hex }) => !ground.includes(hex)).map(({ rank }) => rank),
    ...Array.from({ length: RULES.banners - own.length }, () => 2),
  ]
  return ranks
    .sort((a, b) => b - a)
    .slice(0, ground.filter(hex => hex !== view.robber && !isOn(hex)).length)
    .reduce((sum, rank) => sum + rank, 0)
}

const sumOf = (all: readonly { rank: number }[]) => all.reduce((sum, { rank }) => sum + rank, 0)

/**
 * The most ranks that these cards bring to the ground in this turn, with `count` banners at most. Each
 * march ends on a free hex (R-BAN-3), and one banner arrives before the next one leaves.
 */
function canBring(
  view: PublicView,
  me: Seat,
  ground: readonly Hex[],
  { wool, wheat }: ResourceCounts,
  count: number = RULES.banners
): Fresh[] {
  const { hexes } = layoutOf(view.board).map
  const ranks = hexes.map((_, hex) => startRank(view, me, hex))
  const inReach = hexes.map((_, hex) => {
    const reached = new Set([hex])
    for (let step = 0; step < RULES.marchSteps; step++) {
      for (const from of [...reached]) {
        for (const next of hexes[from].neighbours) if (next !== null) reached.add(next)
      }
    }
    return [...reached]
  })
  const bring = (
    own: readonly { hex: Hex; rank: number }[],
    has: { wool: number; wheat: number; free: number },
    left: number
  ): Fresh[] => {
    let best: Fresh[] = []
    if (left === 0) return best
    const isFree = (hex: Hex) => hex !== view.robber && !own.some(banner => banner.hex === hex)
    for (const to of ground.filter(isFree)) {
      // Backwards from there. A map also visits what is added on the way.
      const marches = new Map([[to, 0]])
      for (const [hex, far] of marches) {
        if (!isFree(hex)) continue
        for (const from of inReach[hex]) if (!marches.has(from)) marches.set(from, far + 1)
      }
      const farFrom = (hex: Hex) => marches.get(hex) ?? Infinity
      const recruits = [1, 2].flatMap(rank => {
        const starts = [...marches.keys()].filter(hex => ranks[hex] === rank && isFree(hex))
        return own.length < RULES.banners && starts.length > 0
          ? [{ hex: starts[0], rank, isNew: true }]
          : []
      })
      const away = own.filter(({ hex }) => !ground.includes(hex))
      for (const { hex, rank, isNew } of [
        ...away.map(banner => ({ ...banner, isNew: false })),
        ...recruits,
      ]) {
        const wool = has.wool - Number(isNew)
        const wheat = has.wheat - Number(isNew) - Math.max(0, farFrom(hex) - has.free)
        if (wool < 0 || wheat < 0) continue
        const next = [...own.filter(banner => banner.hex !== hex), { hex: to, rank }]
        const free = Math.max(0, has.free - farFrom(hex))
        const all = [{ rank, isNew }, ...bring(next, { wool, wheat, free }, left - 1)]
        if (sumOf(all) > sumOf(best)) best = all
      }
    }
    return best
  }
  const free = murallasOf(view)?.turn.free_marches ?? 0
  return bring(bannersOf(view, me), { wool, wheat, free }, count)
}

/** All that the owner could add, what they can pay first. With `now` only what those cards do together. */
function ownWays(
  view: PublicView,
  me: Seat,
  { city, ground }: Siege,
  hand?: ResourceCounts,
  now?: ResourceCounts
) {
  const all = murallasOf(view)
  const fresh = now ? canBring(view, me, ground, now, 1) : couldBring(view, me, ground)
  const isPayable = (cost: ResourceCounts) => !hand || totalOf(missingFrom(hand, cost)) === 0
  const found: (Way & { canPay: boolean })[] = []
  if (!city.hasWall) {
    found.push({ type: 'wall', value: RULES.wallDefence, canPay: isPayable(costOf('wall')) })
  }
  if (fresh.length > 0) {
    const [{ rank, isNew }] = fresh
    const canPay = !!now || isPayable(isNew ? costOf('recruit') : marchCost(view))
    found.push({ type: isNew ? 'recruit' : 'banner', value: rank, canPay })
  }
  if (!city.quarters.includes('watch')) {
    const cost = quarterCost(view, city, 'watch')
    found.push({ type: 'watch', value: RULES.watchDefence, canPay: isPayable(cost) })
  }
  const hasProclaimed = isTurnOf(view, me) && all?.turn.proclaimed
  if (all?.board.watch === 'ambush' && !all.raid.ambushed && !hasProclaimed) {
    const steel = edictCost(view, me, 'ambush')
    const has = hand?.[GOOD_OF.watch] ?? 0
    found.push({ type: 'ambush', value: RULES.ambush, canPay: !hand || has >= steel })
    // Both are paid with the same good, and the ambush is worth more. With the quarter it is cheaper.
    const watch = found.find(({ type }) => type === 'watch')
    const both = RULES.edictCost + (quarterCost(view, city, 'watch')[GOOD_OF.watch] ?? 0)
    if (now && watch && has >= steel && has < both) watch.canPay = false
  }
  found.sort((a, b) => Number(b.canPay) - Number(a.canPay))
  return {
    found: found
      .filter(({ canPay }) => canPay || !now)
      .map(({ type, value }): Way => ({ type, value })),
    banners: sumOf(now ? canBring(view, me, ground, now) : fresh),
  }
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
  // The quarter comes first: it makes the ambush cheaper.
  ways?.sort((a, b) => Number(b.type === 'watch') - Number(a.type === 'watch'))
  return ways && { ways, isAll: true }
}

/** For the owner of the named city. */
function forOwner(
  view: PublicView,
  me: Seat,
  siege: Siege,
  hand?: ResourceCounts,
  now?: ResourceCounts
): Advice | null {
  const { strength, defence, alone, holds, laurel } = siege
  if (laurel === me) return null
  const missing = strength - (holds ? alone : defence)
  const { found, banners } = ownWays(view, me, siege, hand, now)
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
  if (!now) return { type: 'ask_help', missing }
  const others = found.filter(({ type }) => type !== 'banner' && type !== 'recruit')
  const most = banners + valueOf(others)
  return { type: 'ask_help', missing, most }
}

/** For somebody else: among equals the first one clockwise from the owner wins (R-RAID-6). */
function forRival(view: PublicView, me: Seat, siege: Siege, now?: ResourceCounts): Advice | null {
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
  if (now) {
    const most = sumOf(canBring(view, me, ground, now))
    if (most < ranks) return { type: 'too_far', ranks, most }
  } else if (roomFor(view, me, ground) < ranks) return null
  return { type: 'take_laurel', ranks, hasSome: mine > 0 }
}

/** The parts of a turn that the player has before the attack that the next round may bring (R-RAID-2). */
function partsLeft(view: PublicView, me: Seat): number {
  const day = murallasOf(view)?.raid.day ?? 0
  if (RULES.attackDay - day > roundDays(view) || !('turn' in view.phase)) return Infinity
  const { number, first } = view.phase.turn
  const count = view.players.length
  const place = (me - first + count) % count
  const isPaired = count > 4
  const now = (isPaired ? Math.floor((number - 1) / 2) : number - 1) % count
  const isPartner = isPartnerPart(view)
  return Array.from({ length: count - now }, (_, index) => now + index).filter(
    turn =>
      (turn === place && !(turn === now && isPartner)) || (isPaired && (turn + 3) % count === place)
  ).length
}

/** What this reader can do about the siege, or null when there is nothing to do or to say. */
export function adviceOf(view: PublicView, me: Seat | null, hand?: ResourceCounts): Advice | null {
  const siege = me === null || isOver(view) ? null : siegeOf(view)
  const parts = me === null ? 0 : partsLeft(view, me)
  if (me === null || !siege || parts === 0) return null
  const now = parts === 1 && isTurnOf(view, me) ? hand : undefined
  return siege.city.seat === me
    ? forOwner(view, me, siege, hand, now)
    : forRival(view, me, siege, now)
}
