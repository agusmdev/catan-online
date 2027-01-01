import type { Resource, ResourceTerrain } from '@/lib/engine/contract'

/** What a den gives its holder, by its terrain (R-VOY-123). */
export const RESOURCE_OF: Readonly<Record<ResourceTerrain, Resource>> = {
  forest: 'wood',
  hills: 'brick',
  pasture: 'wool',
  fields: 'wheat',
  mountains: 'ore',
}
