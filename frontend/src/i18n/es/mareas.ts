import { capitalize, plural } from '../format'
import type { Terms } from '../terms'
import { did, type Who } from './status'

type Hidden =
  | { terrain: 'forest' | 'hills' | 'pasture' | 'fields' | 'mountains' }
  | 'desert'
  | 'fair'
  | 'sea'

/** The expansion Mareas: ships, islands and the corsair (contracts/mareas.md). */
export const mareas = (terms: Terms) => {
  const { ship, fair, corsair, settlement } = terms
  const flag = 'La bandera de cada isla nueva da 2 puntos a quien más construyó allí.'
  return {
    name: 'Mareas',
    about: `Construye ${ship.many}, cruza el agua y funda ${settlement.many} en otras islas.`,
    scenario: 'Escenario',
    /** `about` says what the board is like, and `goal` what gives points there. */
    scenarios: {
      dos_orillas: {
        name: 'Dos orillas',
        about: 'Una isla grande y, enfrente, una franja de tierras sin dueño.',
        goal: `${flag} Quien primero sume 3 en la otra orilla, donde ${settlement.a} cuenta 1 y ${terms.city.a}, 2, gana 2 puntos más.`,
      },
      collar: {
        name: 'El collar',
        about: 'Muchas islas pequeñas alrededor de una laguna.',
        goal: `${flag} Quien primero construya en cuatro islas cierra el collar y gana 2 puntos más.`,
      },
      bruma: {
        name: 'Tierra de bruma',
        about: 'Tres bancos de niebla rodean tu isla, y se abren cuando llegas por mar.',
        goal: `${flag} Cada tres hexágonos de niebla que levantes ganas 1 punto.`,
      },
      faros: {
        name: 'Los faros',
        about: 'Una isla en el centro y faros apagados en el horizonte.',
        goal: `${flag} Encender un faro da 1 punto, y solo lo enciende quien llega primero. ${capitalize(corsair.the)} no captura ${ship.many} junto a un faro encendido.`,
      },
      penon: {
        name: 'El peñón',
        about: `${capitalize(corsair.the)} se esconde en un peñón entre las dos islas.`,
        goal: `${flag} Con ${ship.a} tuyo en un borde del peñón puedes embestirlo una vez por turno: gastas ese ${ship.one} y 1 de ${terms.ore.one}, y ganas 1 punto. Cuando cae, quien más embistió gana 2 puntos más. ${capitalize(corsair.the)} no cierra esos bordes.`,
      },
      ferias: {
        name: `Ruta de los ${fair.many}`,
        about: `Alrededor de la isla hay ${fair.many}, cada uno en su propio islote.`,
        goal: `${flag} Cada ${fair.one} donde construyas da 1 punto más.`,
      },
      archipielago: {
        name: 'Archipiélago',
        about: 'Islas dibujadas al azar en cada partida. Empiezas en la que quieras.',
        goal: flag,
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
      crag: (left: number, place: string) =>
        left > 0
          ? `El peñón, con fuerza ${left}, está en ${place}`
          : `Las ruinas del peñón están en ${place}`,
    },
    guide: {
      progress: 'Cómo va cada quien',
      /** What a player has: flags, what counts for the goal, and ships in the box. */
      flags: (amount: number) => plural(amount, { one: '1 bandera', other: `${amount} banderas` }),
      shipsLeft: (amount: number) => `${ship.count(amount)} por usar`,
      lifted: (amount: number) =>
        plural(amount, { one: '1 hexágono de niebla', other: `${amount} hexágonos de niebla` }),
      lights: (amount: number) => plural(amount, { one: '1 faro', other: `${amount} faros` }),
      hits: (amount: number) =>
        plural(amount, { one: '1 embestida', other: `${amount} embestidas` }),
      prize: 'objetivo cumplido',
      crag: (left: number) => (left > 0 ? `Fuerza del peñón: ${left}.` : 'El peñón cayó.'),
      dark: (amount: number) =>
        plural(amount, { one: 'Queda 1 faro apagado.', other: `Quedan ${amount} faros apagados.` }),
      rules: 'Lo que cambia',
      /** Each with the sign beside it. */
      list: [
        {
          sign: 'ship',
          rule: `${capitalize(ship.a)} cuesta 2 de ${terms.wood.one}. Va por el agua y la costa, desde una construcción tuya o desde otro ${ship.one} tuyo. Al empezar, y con la carta ${terms.road_building.title}, puedes colocar ${ship.many} en lugar de ${terms.road.many}. En la costa a la que llega puedes construir ${settlement.a}.`,
        },
        {
          sign: 'island',
          rule: `Dos veces por turno puedes mover ${ship.a} que tenga un extremo libre. ${capitalize(ship.theMany)} cuentan para ${terms.longest_road.the}. Se unen a tus ${terms.road.many} solo en una construcción tuya.`,
        },
        {
          sign: 'flag',
          rule: `Una isla donde nadie empezó tiene una bandera, que da 2 puntos. La planta quien construye allí primero, y se la queda quien llega a tener más: ${settlement.a} cuenta 1 y ${terms.city.a}, 2.`,
        },
        {
          sign: 'corsair',
          rule: `Con un 7 o un ${terms.knight.one} puedes mover ${corsair.the} en lugar de ${terms.robber.the}: cierra su hexágono a ${ship.theMany} y captura uno ajeno con un extremo libre, que vuelve a la caja de su dueño.`,
        },
        {
          sign: 'fair',
          rule: `${capitalize(fair.a)} no tiene número ni da cartas. Si construyes ahí, cambias con el banco 2 cartas iguales por 1, salvo que ${terms.robber.the} esté encima.`,
        },
        {
          sign: 'fog',
          rule: `La niebla se levanta cuando ${ship.a} o una construcción tuya llega a una de sus esquinas. ${capitalize(terms.road.theMany)} no la levantan.`,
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
        needs: `Se mueve ${ship.a} con un extremo libre, dos veces por turno.`,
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
      capture: {
        name: corsair.title,
        ask: `Elige qué ${ship.one} captura ${corsair.the}`,
        trial: `¿Este ${ship.one}?`,
        confirm: 'Capturar',
        /** Whose it is, before the name of its place. */
        ofColour: (colour: string) => `${ship.title} ${colour}`,
      },
      ram: {
        name: 'Embestir el peñón',
        ask: `Elige con qué ${ship.one} embistes`,
        trial: `¿Gastas este ${ship.one}?`,
        confirm: 'Embestir',
        needs: `Necesitas ${ship.a} en un borde del peñón. Se puede una vez por turno.`,
      },
    },
    toWin: (points: number) => `Gana quien llega a ${points} puntos.`,
    capture: (name: string) => `${name} elige qué ${ship.one} captura ${corsair.the}.`,
    event: {
      ship_built: {
        setup: (who: Who) => `${did(who, 'Colocaste', 'colocó')} ${ship.a}.`,
        purchase: (who: Who) => `${did(who, 'Construiste', 'construyó')} ${ship.a}.`,
        road_building: (who: Who) => `${did(who, 'Colocaste', 'colocó')} ${ship.a} gratis.`,
      },
      ship_moved: (who: Who) => `${did(who, 'Moviste', 'movió')} ${ship.a}.`,
      /** `where`: null when the board is not at hand. */
      corsair_moved: (who: Who, where: { row: number; place: number } | null) =>
        `${did(who, 'Moviste', 'movió')} ${corsair.the}${where ? ` a la fila ${where.row}, hexágono ${where.place}` : ''}.`,
      ship_captured: (who: Who, victim: Who) =>
        victim.me
          ? `${did(who, 'Capturaste', 'capturó')} ${ship.a} tuyo.`
          : `${did(who, 'Capturaste', 'capturó')} ${ship.a} de ${victim.name}.`,
      flag_won: (who: Who, previous: Who | null) =>
        previous === null
          ? `${did(who, 'Plantaste', 'plantó')} la bandera de una isla nueva.`
          : previous.me
            ? `${did(who, 'Ganaste', 'te ganó')} la bandera de una isla.`
            : `${did(who, 'Le ganaste', 'le ganó')} a ${previous.name} la bandera de una isla.`,
      fog_lifted: (who: Who, what: Hidden) => {
        const found =
          what === 'sea'
            ? 'solo había agua'
            : `apareció ${terms[typeof what === 'string' ? what : what.terrain].a}`
        return `${did(who, 'Levantaste', 'levantó')} la niebla: ${found}.`
      },
      light_lit: (who: Who) => `${did(who, 'Encendiste', 'encendió')} un faro.`,
      crag_rammed: (who: Who, left: number) =>
        `${did(who, 'Embestiste', 'embistió')} el peñón. ${left > 0 ? `Le queda fuerza ${left}.` : ''}`.trim(),
      crag_fallen: (who: Who | null) =>
        who
          ? `El peñón cayó. ${did(who, 'Fuiste quien más lo embistió', 'fue quien más lo embistió')}.`
          : 'El peñón cayó, y nadie lo embistió más que los demás.',
      prize_won: (who: Who) => `${did(who, 'Cumpliste', 'cumplió')} el objetivo del escenario.`,
    },
  }
}
