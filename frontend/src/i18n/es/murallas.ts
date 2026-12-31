import { capitalize, listAnd, number, plural } from '../format'
import type { CardCode, Terms } from '../terms'
import { resourceList } from './game'
import { did, type Who } from './status'

type Branch = 'works' | 'fair' | 'watch'
type Face = 'march' | 'forced_march' | 'muster' | Branch
type Amounts = Partial<Record<CardCode, number>>

/** The expansion Murallas y Estandartes: cities and their defence (contracts/murallas.md). */
export const wallsAndBanners = (terms: Terms) => {
  const { banner, city, landmark, raid, robber, ruin, supply, wall } = terms
  const branches: Record<Branch, string> = {
    works: 'Obra',
    fair: 'Feria',
    watch: 'Guardia',
  }
  /** "de Ana" or "tuyo" */
  const of = (who: Who) => (who.me ? 'tuyo' : `de ${who.name}`)
  return {
    name: `${wall.titleMany} y ${banner.titleMany}`,
    about: `Mejora tus ${city.many}, levanta ${wall.many} y recluta ${banner.many} antes de que llegue ${raid.the}.`,
    summary: 'gana quien llega a 14 puntos',
    branches,
    landmarks: {
      works: 'Torre del Reloj',
      fair: 'Lonja Mayor',
      watch: 'Ciudadela',
    } satisfies Record<Branch, string>,
    actions: {
      road_crew: `Cuadrilla de ${terms.edge.many}`,
      masons: 'Maestros canteros',
      good_seam: 'Buena veta',
      new_route: 'Nuevo trazado',
      full_kilns: 'Hornos llenos',
      market_day: `Día de ${terms.fair.one}`,
      toll: 'Portazgo',
      forced_barter: 'Trueque forzoso',
      town_feast: 'Fiesta mayor',
      caravan: 'Caravana',
      alarm_bell: 'Toque de rebato',
      levy: 'Leva',
      ambush: 'Emboscada',
      scouts: 'Exploradores',
      safe_conduct: 'Salvoconducto',
    },
    sack: {
      own: `${capitalize(raid.the)} entró: elige qué ${city.one} paga`,
      other: (names: string[]) =>
        `${listAnd(names)} ${plural(names.length, { one: 'elige', other: 'eligen' })} qué ${city.one} paga`,
    },
    retreat: {
      own: `Desplazaron tu ${banner.one}: elige a dónde se retira`,
      other: (name: string) => `${name} elige a dónde se retira su ${banner.one}`,
    },
    event: {
      event_rolled: (face: Face) =>
        ({
          march: `Dado de sucesos: ${raid.the} avanza.`,
          forced_march: `Dado de sucesos: ${raid.the} avanza a marchas forzadas.`,
          muster: 'Dado de sucesos: alarde.',
          works: `Dado de sucesos: ${branches.works}.`,
          fair: `Dado de sucesos: ${branches.fair}.`,
          watch: `Dado de sucesos: ${branches.watch}.`,
        })[face],
      raid_moved: (day: number) => `${capitalize(raid.the)} está en la jornada ${number(day)}.`,
      raid_attacked: (strength: number, defence: number, held: boolean) =>
        `${capitalize(raid.the)} atacó con fuerza ${number(strength)} contra ${number(defence)}: ${held ? 'la defensa resistió' : 'la defensa cayó'}.`,
      laurel_won: (who: Who) => `${did(who, 'Ganaste', 'ganó')} un laurel.`,
      cards_taken: (who: Who, cards: Amounts) =>
        `${did(who, 'Tomaste', 'tomó')} ${resourceList(terms, cards)} de ${supply.the}.`,
      wall_lost: (who: Who) => `${did(who, 'Perdiste', 'perdió')} ${wall.a}.`,
      city_ruined: (who: Who) => `Una ${city.one} ${who.me ? 'tuya' : of(who)} quedó en ruinas.`,
      banner_mustered: (who: Who) => `${capitalize(banner.a)} ${of(who)} se puso en guardia.`,
      action_drawn: (who: Who, card: string) =>
        `${did(who, 'Recibiste', 'recibió')} ${terms.action_card.the} ${card}.`,
      action_drawn_hidden: (who: Who, branch: Branch) =>
        `${did(who, 'Recibiste', 'recibió')} ${terms.action_card.a} de ${branches[branch]}.`,
      action_sold: (who: Who, card: string) =>
        `${did(who, 'Vendiste', 'vendió')} ${terms.action_card.the} ${card}.`,
      action_sold_hidden: (who: Who, branch: Branch) =>
        `${did(who, 'Vendiste', 'vendió')} ${terms.action_card.a} de ${branches[branch]}.`,
      action_played: (who: Who, card: string) =>
        `${did(who, 'Jugaste', 'jugó')} ${terms.action_card.the} ${card}.`,
      branch_raised: (who: Who, branch: Branch, level: number) =>
        `${did(who, 'Subiste', 'subió')} ${branches[branch]} al nivel ${number(level)}.`,
      landmark_taken: (who: Who, name: string) =>
        `${did(who, 'Conseguiste', 'consiguió')} ${landmark.the}: ${name}.`,
      wall_built: (who: Who) => `${did(who, 'Levantaste', 'levantó')} ${wall.a}.`,
      city_repaired: (who: Who) => `${did(who, 'Reparaste', 'reparó')} ${ruin.a}.`,
      banner_recruited: (who: Who) => `${did(who, 'Reclutaste', 'reclutó')} ${banner.a}.`,
      banner_promoted: (who: Who, rank: number) =>
        `${did(who, 'Ascendiste', 'ascendió')} ${banner.a} al rango ${number(rank)}.`,
      banner_rallied: (who: Who) => `${did(who, 'Pusiste', 'puso')} en guardia ${banner.a}.`,
      banner_marched: (who: Who) => `${capitalize(banner.a)} ${of(who)} marchó.`,
      banner_displaced: (who: Who) => `Desplazaron ${banner.a} ${of(who)}.`,
      banner_retreated: (who: Who) => `${capitalize(banner.a)} ${of(who)} se retiró.`,
      banner_dismissed: (who: Who) =>
        `${capitalize(banner.a)} ${of(who)} no tenía a dónde ir y volvió con ${who.me ? 'los tuyos' : 'los suyos'}.`,
      robber_chased: (who: Who) => `${did(who, 'Ahuyentaste', 'ahuyentó')} ${robber.toThe}.`,
      bartered: (who: Who, victim: Who, get: Amounts, give: Amounts, wanted: CardCode) => {
        const whom = victim.me ? 'contigo' : `con ${victim.name}`
        return resourceList(terms, get)
          ? `${did(who, 'Trocaste', 'trocó')} ${whom} ${resourceList(terms, give)} por ${resourceList(terms, get)}.`
          : `${did(who, 'Pediste', 'pidió')} ${terms[wanted].one} en un trueque ${whom}, pero no había.`
      },
      banner_ambushed: (who: Who) => `${capitalize(banner.a)} ${of(who)} cayó en una emboscada.`,
      road_moved: (who: Who) => `${did(who, 'Cambiaste', 'cambió')} de lugar ${terms.road.a}.`,
    },
  }
}
