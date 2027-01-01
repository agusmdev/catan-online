import {
  CARD_KIND_VALUES,
  GOOD_VALUES,
  RESOURCE_VALUES,
  type CardKind,
  type Resource,
  type ResourceCounts,
  type SupplyLevel,
  type SupplyLevels,
  type TradeRates,
} from '@/lib/engine/contract'

export const NO_RESOURCES: ResourceCounts = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }

/**
 * Builds the counts from a function of the kind of card. A good without cards has no key: the engine
 * refuses a written 0.
 */
export function mapResources(count: (kind: CardKind) => number): ResourceCounts {
  const counts: ResourceCounts = {
    wood: count('wood'),
    brick: count('brick'),
    wool: count('wool'),
    wheat: count('wheat'),
    ore: count('ore'),
  }
  for (const good of GOOD_VALUES) {
    const cards = count(good)
    if (cards) counts[good] = cards
  }
  return counts
}

/** A good without cards has no key. */
export const countOf = (counts: ResourceCounts, kind: CardKind) => counts[kind] ?? 0

export const totalOf = (counts: ResourceCounts) =>
  CARD_KIND_VALUES.reduce((sum, kind) => sum + countOf(counts, kind), 0)

export const isResource = (kind: CardKind): kind is Resource =>
  RESOURCE_VALUES.some(resource => resource === kind)

export const withResource = (counts: ResourceCounts, changed: CardKind, change: number) =>
  mapResources(kind => countOf(counts, kind) + (kind === changed ? change : 0))

/** The kinds that a price or an offer names, in the usual order. */
export const kindsIn = (counts: ResourceCounts) =>
  CARD_KIND_VALUES.filter(kind => countOf(counts, kind) > 0)

/** The cards of `cost` that `hand` does not have. */
export const missingFrom = (hand: ResourceCounts, cost: ResourceCounts) =>
  mapResources(kind => Math.max(0, countOf(cost, kind) - countOf(hand, kind)))

export const sameResources = (a: ResourceCounts, b: ResourceCounts) =>
  CARD_KIND_VALUES.every(kind => countOf(a, kind) === countOf(b, kind))

/** What everybody may know of the supply (O-VIEW-3). A good that ran out has no key. */
export const levelOf = (supply: SupplyLevels, kind: CardKind): SupplyLevel => supply[kind] ?? 'none'

export const ratesOf = (rates: TradeRates, kind: CardKind): number[] => rates[kind] ?? []
export const bestRate = (rates: TradeRates, kind: CardKind) => Math.min(...ratesOf(rates, kind))
