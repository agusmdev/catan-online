import type { Terms } from '../terms'

/** What a room says of Murallas y Estandartes before it is chosen. The rest: murallas-game.ts. */
export const murallas = ({ banner, city, raid, wall }: Terms) => ({
  name: `${wall.titleMany} y ${banner.titleMany}`,
  about: `Mejora tus ${city.many}, levanta ${wall.many} y recluta ${banner.many} antes de que llegue ${raid.the}.`,
  summary: 'gana quien llega a 14 puntos',
})
