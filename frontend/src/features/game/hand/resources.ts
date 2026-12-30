import { RESOURCE_VALUES, type Resource, type ResourceCounts } from '@/lib/engine/contract'

export const NO_RESOURCES: ResourceCounts = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }

/** Builds the five counts from a function of the resource. */
export const mapResources = (count: (resource: Resource) => number): ResourceCounts => ({
  wood: count('wood'),
  brick: count('brick'),
  wool: count('wool'),
  wheat: count('wheat'),
  ore: count('ore'),
})

export const totalOf = (counts: ResourceCounts) =>
  RESOURCE_VALUES.reduce((sum, resource) => sum + counts[resource], 0)

export const withResource = (counts: ResourceCounts, resource: Resource, change: number) => ({
  ...counts,
  [resource]: counts[resource] + change,
})

export const sameResources = (a: ResourceCounts, b: ResourceCounts) =>
  RESOURCE_VALUES.every(resource => a[resource] === b[resource])
