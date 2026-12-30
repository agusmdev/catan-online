/** Colours of the simple shapes and of the light. The finished models bring their own. */
import type { Colour, ResourceTerrain } from '@/lib/engine/contract'

export type Terrain = ResourceTerrain | 'desert'

export const THING = {
  trunk: '#5b3b22',
  clay: '#96472a',
  brick: '#a84f2e',
  wool: '#f3ead6',
  wheat: '#f0c35a',
  sail: '#f1e6cb',
  plank: '#8a6136',
  oak: '#6d4527',
  gold: '#e0a92f',
  ink: '#1d1420',
  vermilion: '#b3271b',
}

/**
 * The colours of the players, by the codes of the rules contract. This is the one place for them.
 * Chosen by the distance (CIEDE2000) of the drawn pixels from every terrain and from each other, by
 * day and by night, also without red, green or blue cones. Red leans away from clay and orange.
 */
export const PLAYER: Record<Colour, string> = {
  blue: '#1450e0',
  red: '#c60b26',
  orange: '#ff8f00',
  white: '#ffffff',
  green: '#03a68b',
  brown: '#290c03',
}
/** The mark of each player on their pieces, as in features/board: bars, line, chevrons, dots, diamonds, crosses. */
export const PATTERN: Record<Colour, number> = {
  blue: 0,
  red: 1,
  orange: 2,
  white: 3,
  green: 4,
  brown: 5,
}

/** Our own sea, by the time of the day. The light and the table come from the hall. */
export const SEA = { day: '#2a6f96', night: '#1d5478' }
