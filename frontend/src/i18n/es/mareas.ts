import { capitalize, listAnd, listOr, plural } from '../format'
import type { ResourceCode, Terms } from '../terms'
import { did, type Who } from './status'

type Hidden =
  | { terrain: 'forest' | 'hills' | 'pasture' | 'fields' | 'mountains' }
  | 'desert'
  | 'fair'
  | 'sea'

/** The expansion Mareas: ships, islands and the corsair (contracts/mareas.md). */
export const mareas = (terms: Terms) => {
  const { ship, fair, corsair, settlement } = terms
  const flag = (points: number) =>
    `Una bandera por cada isla nueva: ${plural(points, { one: '1 punto', other: `${points} puntos` })}.`
  return {
    name: 'Mareas',
    about: `Construye ${ship.many}, cruza el agua y funda ${settlement.many} en otras islas.`,
    scenario: 'Escenario',
    /** `about` says what the board is like, and `goal` what gives points there. */
    scenarios: {
      dos_orillas: {
        name: 'Dos orillas',
        about: 'Una isla grande y, enfrente, una franja de tierras sin dueño.',
        goal: `${flag(2)} Quien primero tenga tres construcciones en la otra orilla gana 2 puntos más.`,
      },
      collar: {
        name: 'El collar',
        about: 'Muchas islas pequeñas alrededor de una laguna.',
        goal: `${flag(1)} Quien primero construya en cuatro islas cierra el collar y gana 2 puntos más.`,
      },
      bruma: {
        name: 'Tierra de bruma',
        about: 'Más allá de la costa todo es niebla, y se levanta cuando llegas.',
        goal: `${flag(2)} Cada tres hexágonos de niebla que levantes ganas 1 punto.`,
      },
      faros: {
        name: 'Los faros',
        about: 'Una isla en el centro y faros apagados en el horizonte.',
        goal: `${flag(2)} Encender un faro da 1 punto, y solo lo enciende quien llega primero.`,
      },
      guarida: {
        name: 'La guarida',
        about: `${capitalize(corsair.the)} tiene su fuerte entre las dos islas.`,
        goal: `${flag(2)} Cada golpe a la guarida da 1 punto. Cuando cae, quien más golpeó gana 2 puntos más.`,
      },
      ferias: {
        name: `Ruta de los ${fair.many}`,
        about: `Alrededor de la isla hay ${fair.many} que dan lo que elijas.`,
        goal: `${flag(2)} Cada ${fair.one} donde construyas da 1 punto más.`,
      },
      archipielago: {
        name: 'Archipiélago',
        about: 'Islas dibujadas al azar en cada partida. Empiezas en la que quieras.',
        goal: flag(1),
      },
    },
    toWin: (points: number) => `Gana quien llega a ${points} puntos.`,
    choose: {
      own: (count: number) =>
        plural(count, {
          one: `${capitalize(fair.the)} te da una carta: elige cuál.`,
          other: `${capitalize(fair.the)} te da ${count} cartas: elige una.`,
        }),
      other: (names: string[]) =>
        `${listAnd(names)} ${plural(names.length, { one: 'elige', other: 'eligen' })} en ${fair.the}.`,
      take: (resource: ResourceCode) => `Tomar ${terms[resource].one}`,
    },
    /** Placing a ship, and its row in the panel for building. */
    ship: {
      name: ship.title,
      ask: `Elige dónde va tu ${ship.one}`,
      trial: `¿${capitalize(ship.a)} aquí?`,
      confirm: 'Construir',
    },
    steal: {
      own: (targets: string[]) => `Elige a quién le roba ${corsair.the}: ${listOr(targets)}.`,
      other: (name: string) => `${name} elige a quién le roba ${corsair.the}.`,
    },
    event: {
      ship_built: {
        setup: (who: Who) => `${did(who, 'Colocaste', 'colocó')} ${ship.a}.`,
        purchase: (who: Who) => `${did(who, 'Construiste', 'construyó')} ${ship.a}.`,
        road_building: (who: Who) => `${did(who, 'Colocaste', 'colocó')} ${ship.a} gratis.`,
      },
      ship_moved: (who: Who) => `${did(who, 'Moviste', 'movió')} ${ship.a}.`,
      corsair_moved: (who: Who) => `${did(who, 'Moviste', 'movió')} ${corsair.the}.`,
      good_chosen: (who: Who, resource: ResourceCode) =>
        `${did(who, 'Tomaste', 'tomó')} ${terms[resource].one} en ${fair.the}.`,
      flag_won: (who: Who) => `${did(who, 'Plantaste', 'plantó')} una bandera en una isla nueva.`,
      fog_lifted: (who: Who, what: Hidden, card: ResourceCode | null) => {
        const found =
          what === 'sea'
            ? 'solo había agua'
            : `apareció ${terms[typeof what === 'string' ? what : what.terrain].a}`
        const lifted = `${did(who, 'Levantaste', 'levantó')} la niebla: ${found}.`
        return card ? `${lifted} ${did(who, 'Tomaste', 'tomó')} ${terms[card].one}.` : lifted
      },
      light_lit: (who: Who) => `${did(who, 'Encendiste', 'encendió')} un faro.`,
      lair_struck: (who: Who, left: number) =>
        `${did(who, 'Golpeaste', 'golpeó')} la guarida. ${left > 0 ? `Le queda fuerza ${left}.` : ''}`.trim(),
      lair_fallen: (who: Who | null) =>
        who
          ? `La guarida cayó. ${did(who, 'Fuiste quien más la golpeó', 'fue quien más la golpeó')}.`
          : 'La guarida cayó, y nadie la golpeó más que los demás.',
      prize_won: (who: Who) => `${did(who, 'Cumpliste', 'cumplió')} el objetivo del escenario.`,
    },
  }
}
