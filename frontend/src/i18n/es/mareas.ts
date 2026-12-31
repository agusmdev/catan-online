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
        goal: `${flag(2)} Con ${ship.a} tuyo en un borde de la guarida puedes golpearla una vez por turno, por 1 de ${terms.wood.one} y 1 de ${terms.ore.one}. Cada golpe da 1 punto. Cuando cae, quien más golpeó gana 2 puntos más.`,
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
    /** What the pictures of the board show, for who does not see them. */
    board: {
      title: (name: string) => `${name}, en el tablero`,
      ships: (name: string, places: string[]) =>
        `${ship.count(places.length)} de color ${name}: ${places.join('; ')}`,
      corsair: (place: string) => `${capitalize(corsair.the)} está en ${place}`,
      flag: (name: string, place: string) => `Bandera de color ${name}. ${place}`,
      light: (name: string | null, place: string) =>
        `${name ? `Faro encendido de color ${name}` : 'Faro apagado'} en ${place}`,
      lair: (left: number, place: string) =>
        left > 0
          ? `La guarida, con fuerza ${left}, está en ${place}`
          : `Las ruinas de la guarida están en ${place}`,
    },
    guide: {
      progress: 'Cómo va cada quien',
      /** What a player has: flags, what counts for the goal, and ships in the box. */
      flags: (amount: number) => plural(amount, { one: '1 bandera', other: `${amount} banderas` }),
      shipsLeft: (amount: number) => `${ship.count(amount)} por usar`,
      lifted: (amount: number) =>
        plural(amount, { one: '1 hexágono de niebla', other: `${amount} hexágonos de niebla` }),
      lights: (amount: number) => plural(amount, { one: '1 faro', other: `${amount} faros` }),
      hits: (amount: number) => plural(amount, { one: '1 golpe', other: `${amount} golpes` }),
      prize: 'objetivo cumplido',
      lair: (left: number) => (left > 0 ? `Fuerza de la guarida: ${left}.` : 'La guarida cayó.'),
      dark: (amount: number) =>
        plural(amount, { one: 'Queda 1 faro apagado.', other: `Quedan ${amount} faros apagados.` }),
      rules: 'Lo que cambia',
      /** Each with the sign beside it. */
      list: [
        {
          sign: 'ship',
          rule: `${capitalize(ship.a)} cuesta 1 de ${terms.wood.one} y 1 de ${terms.wool.one}. Va por el agua y la costa, desde una construcción tuya o desde otro ${ship.one} tuyo. Al empezar, y con la carta ${terms.road_building.title}, puedes colocar ${ship.many} en lugar de ${terms.road.many}.`,
        },
        {
          sign: 'island',
          rule: `Una vez por turno puedes mover ${ship.a} que tenga un extremo libre, si no es de este turno. ${capitalize(ship.theMany)} cuentan para ${terms.longest_road.the}. Se unen a tus ${terms.road.many} solo en una construcción tuya.`,
        },
        {
          sign: 'flag',
          rule: `Tu primer ${settlement.one} en una isla donde no tienes nada planta una bandera, que da puntos para siempre.`,
        },
        {
          sign: 'corsair',
          rule: `Con un 7 o un ${terms.knight.one} puedes mover ${corsair.the} en lugar de ${terms.robber.the}: cierra su hexágono a ${ship.theMany} y le roba a quien navega ahí.`,
        },
        {
          sign: 'fair',
          rule: `${capitalize(fair.a)} te da la carta que elijas, una por ${settlement.one} y dos por ${terms.city.one}.`,
        },
        {
          sign: 'fog',
          rule: 'La niebla se levanta cuando llegas a una de sus esquinas, y te da una carta de lo que había debajo.',
        },
      ] as const,
    },
    /** What the player puts on the board: see PieceText in features/expansions/parts.ts. */
    pieces: {
      ship: {
        name: ship.title,
        ask: `Elige dónde va tu ${ship.one}`,
        trial: `¿${capitalize(ship.a)} aquí?`,
        confirm: 'Construir',
      },
      'free-ship': {
        name: ship.title,
        ask: `Elige dónde va tu ${ship.one}`,
        trial: `¿${capitalize(ship.a)} aquí?`,
        confirm: 'Colocar',
        swap: `Mejor ${ship.a}`,
      },
      'ship-from': {
        name: `${ship.title} ya ${ship.agree('colocad')}`,
        ask: `Elige qué ${ship.one} se mueve`,
        trial: `¿Este ${ship.one}?`,
        confirm: 'Mover',
      },
      'ship-to': {
        name: `Mover ${ship.a}`,
        ask: 'Elige adónde va',
        trial: '¿Lo mueves aquí?',
        confirm: 'Mover',
      },
      corsair: {
        name: corsair.title,
        ask: `Elige adónde va ${corsair.the}`,
        trial: `¿Mueves ${corsair.the} aquí?`,
        confirm: 'Mover',
        swap: `Mejor ${corsair.the}`,
      },
    },
    strike: {
      action: 'Golpear',
      /** It starts with the word of the button. */
      name: `Golpear la guarida por 1 de ${terms.wood.one} y 1 de ${terms.ore.one}, da 1 punto`,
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
