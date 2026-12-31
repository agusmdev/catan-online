import {
  CARD_KIND_VALUES,
  RESOURCE_VALUES,
  type CardKind,
  type Resource,
  type ResourceCounts,
} from '@/lib/engine/contract'

export const NO_RESOURCES: ResourceCounts = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }

/** Builds the five counts from a function of the resource. */
export const mapResources = (count: (resource: Resource) => number): ResourceCounts => ({
  wood: count('wood'),
  brick: count('brick'),
  wool: count('wool'),
  wheat: count('wheat'),
  ore: count('ore'),
})

/** A good without cards has no key. */
export const countOf = (counts: ResourceCounts, kind: CardKind) => counts[kind] ?? 0

export const totalOf = (counts: ResourceCounts) =>
  CARD_KIND_VALUES.reduce((sum, kind) => sum + countOf(counts, kind), 0)

export const isResource = (kind: CardKind): kind is Resource =>
  RESOURCE_VALUES.some(resource => resource === kind)

export const withResource = (counts: ResourceCounts, resource: Resource, change: number) => ({
  ...counts,
  [resource]: counts[resource] + change,
})

export const sameResources = (a: ResourceCounts, b: ResourceCounts) =>
  CARD_KIND_VALUES.every(kind => countOf(a, kind) === countOf(b, kind))
