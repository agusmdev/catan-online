import type { Terms } from '../terms'

/** What a room says of Murallas y Estandartes before it is chosen. The rest: murallas-game.ts. */
export const wallsNames = ({ banner, city, raid, wall }: Terms) => ({
  name: `${wall.titleMany} y ${banner.titleMany}`,
  about: `Haz crecer tus ${city.many}, barrio por barrio, y defiéndelas con ${wall.many} y ${banner.many} cuando llegue ${raid.the}.`,
})
