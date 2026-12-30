import type { Colour, Resource, ResourceCounts } from '@/lib/engine/contract'
import type { PlatePlayer } from '@/components/PlayerPlate'
import { t } from '@/i18n/es'

/** Data for the living page only. The real screens get theirs from the engine. */
const { names, you } = t.design.sample

export const RESOURCES: Resource[] = ['wood', 'brick', 'wool', 'wheat', 'ore']
export const COLOURS: Colour[] = ['blue', 'red', 'orange', 'white']

export const PLAYERS: PlatePlayer[] = [
  { name: you, colour: 'blue', points: 7, cards: 8, developments: 2, knights: 2, road: 5 },
  { name: names.red, colour: 'red', points: 6, cards: 4, developments: 1, knights: 3, road: 3 },
  {
    name: names.orange,
    colour: 'orange',
    points: 8,
    cards: 11,
    developments: 0,
    knights: 0,
    road: 7,
  },
  { name: names.white, colour: 'white', points: 4, cards: 2, developments: 3, knights: 1, road: 4 },
]

export const HAND: ResourceCounts = { wood: 3, brick: 1, wool: 2, wheat: 2, ore: 0 }
