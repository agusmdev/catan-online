import { capitalize, number } from '../format'
import type { ResourceCode, Terms } from '../terms'

/** Placing a piece on the board: choose where, try it, confirm. */
export const placing = (terms: Terms) => {
  const { road, settlement, city, robber, corner } = terms
  return {
    cancel: 'Cancelar',
    close: 'Cerrar',
    /** To the step before, in a move of several. */
    back: 'Volver',
    confirm: { road: 'Construir', settlement: 'Construir', city: 'Construir', robber: 'Mover' },
    confirmHere: {
      road: `Construir aquí ${road.the}`,
      settlement: `Construir aquí ${settlement.the}`,
      city: `Construir aquí ${city.the}`,
      robber: `Mover aquí ${robber.the}`,
    },
    /** What to do now. */
    ask: {
      setupSettlement: (round: 1 | 2) =>
        round === 1
          ? `Coloca ${settlement.a} en ${corner.a}`
          : `Coloca ${settlement.agree('otr')} ${settlement.one} en ${corner.a}`,
      setupRoad: `Coloca ${road.a} junto ${settlement.toThe}`,
      freeRoads: (left: number) =>
        left > 1 ? `Coloca ${road.count(left)} gratis` : `Coloca ${road.a} gratis`,
      road: `Elige dónde va tu ${road.one}`,
      settlement: `Elige dónde va tu ${settlement.one}`,
      city: `Elige qué ${settlement.one} será ${city.one}`,
      robber: `Elige a dónde va ${robber.the}`,
    },
    /** Facts for who has never played, never advice. */
    hint: {
      setupSettlement: (round: 1 | 2) =>
        round === 1
          ? 'Produce cuando sale el número de un terreno que toca. Con más puntitos, sale más seguido.'
          : `Recibes 1 carta por cada terreno que toca. ${capitalize(terms.desert.the)} no da nada.`,
      setupRoad: 'Es gratis. Desde ahí seguirás construyendo.',
      freeRoads: (left: number) =>
        left > 1
          ? `La ${road.agree('segund')} puede salir de la ${road.agree('primer')}.`
          : 'Después sigue tu turno.',
      /** Where each may be a road or a piece of the expansion. */
      freePieces: (left: number) =>
        left > 1
          ? 'Después puedes colocar otra pieza gratis, si te queda alguna.'
          : 'Después sigue tu turno.',
    },
    /** Back to what the phase asks for, from what an expansion puts in its place. */
    swap: {
      road: `Mejor ${road.a}`,
      settlement: `Mejor ${settlement.a}`,
      robber: `Mejor ${robber.the}`,
    },
    /** The question about the piece on trial. */
    trial: {
      road: `¿${capitalize(road.a)} aquí?`,
      settlement: `¿${capitalize(settlement.a)} aquí?`,
      city: `¿${capitalize(city.a)} aquí?`,
      robber: `¿${capitalize(robber.the)} aquí?`,
    },
    sending: {
      road: `Construyendo ${road.the}…`,
      settlement: `Construyendo ${settlement.the}…`,
      city: `Construyendo ${city.the}…`,
      robber: `Moviendo ${robber.the}…`,
    },
    /** For the pieces of an expansion. `action` is the button: "Construir aquí". */
    here: (action: string) => `${action} aquí`,
    sendingMove: 'Enviando tu jugada…',
    free: 'Gratis',
    cost: 'Cuesta',
    yields: 'Produce',
    /** "madera con 11" */
    yield: (resource: ResourceCode, value: number) => `${terms[resource].one} con ${number(value)}`,
    gone: 'La partida siguió sin tu confirmación',
    goneHint: 'Se acabó el tiempo antes de que confirmaras.',
    noFreeRoad: `No tienes dónde colocar ${road.many}: la carta se usó sin efecto.`,
    /** The developer page /dev/construir. */
    dev: {
      title: 'Construir en el tablero',
      moment: 'Momento',
      moments: {
        setup: 'Fundación',
        main: 'Turno',
        free: 'Dos gratis',
        free_one: 'Una gratis',
        free_none: 'Ninguna gratis',
        robber: 'Siete',
      },
      answer: 'Servidor',
      answers: {
        yes: 'Acepta',
        slow: 'Tarda',
        no: 'Rechaza',
        late: 'Llega tarde',
      },
      sent: (moves: number) => `Jugadas enviadas: ${number(moves)}`,
      refused: 'No se hizo la jugada',
      illegal: 'Eso ya no es posible. Mira el tablero.',
      outOfDate: 'La partida avanzó antes. Mira el tablero y decide de nuevo.',
      endTurn: 'Terminar turno',
      loading: 'Preparando…',
      expire: 'Agotar el tiempo',
    },
  }
}
