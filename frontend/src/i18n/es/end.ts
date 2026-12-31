import { count, day, listAnd, number, placeNumber } from '../format'
import type { Terms } from '../terms'

const points = (value: number) => count(value, { one: 'punto', other: 'puntos' })
const times = (value: number) => count(value, { one: 'vez', other: 'veces' })

/** What a player had at the end of a game with Murallas, and the points of one laurel, landmark or city. */
interface Walls {
  laurels: number
  landmarks: number
  thriving: number
  ruins: number
  worth: { laurels: number; landmarks: number; thriving: number }
}

/** After the game: its numbers, and the game again move by move. */
export const end = (terms: Terms) => {
  /** "2 laureles (6 puntos)", "1 hito (2 puntos)", "1 ciudad próspera (1 punto)" */
  const wallsGave = ({ laurels, landmarks, thriving, worth }: Walls) =>
    [
      { had: laurels, each: worth.laurels, forms: { one: 'laurel', other: 'laureles' } },
      {
        had: landmarks,
        each: worth.landmarks,
        forms: { one: terms.landmark.one, other: terms.landmark.many },
      },
      {
        had: thriving,
        each: worth.thriving,
        forms: { one: `${terms.city.one} próspera`, other: `${terms.city.many} prósperas` },
      },
    ].flatMap(({ had, each, forms }) =>
      had ? [`${count(had, forms)} (${points(had * each)})`] : []
    )

  return {
    /** The link from the end of a game to its page. */
    open: 'Estadísticas y repetición',

    summary: {
      title: 'Resumen de la partida',
      loading: 'Cargando el resumen…',
      youWon: '¡Ganaste la partida!',
      won: (name: string) => `${name} ganó la partida`,
      kind: { private: 'Partida en sala', ranked: 'Partida clasificatoria' },
      finished: (iso: string) => `Terminó el ${day(iso)}`,
      facts: 'La partida en números',
      duration: 'Duración',
      turns: 'Turnos',
      moves: 'Jugadas',
      /** "1 h 12 min" */
      length: (seconds: number) => {
        const minutes = Math.round(seconds / 60)
        if (minutes < 1) return 'Menos de 1 min'
        const hours = Math.floor(minutes / 60)
        const rest = minutes % 60
        return [...(hours ? [`${number(hours)} h`] : []), ...(rest ? [`${rest} min`] : [])].join(
          ' '
        )
      },
      replay: 'Ver la repetición',
      you: (name: string) => `${name} (tú)`,
    },

    standings: {
      title: 'De dónde salieron los puntos',
      place: placeNumber,
      points,
      abandoned: 'Dejó la partida y siguió un bot',
      replaced: 'Un bot terminó en su lugar',
      /** "3 poblados, 2 ciudades (4 puntos) y Mayor ejército (2 puntos)" */
      sources: (
        from: {
          settlements: number
          cities: number
          longest_road: number
          largest_army: number
          victory_point_cards: number
          expansion: number
        },
        /** Of a game with Murallas. */
        walls: Walls | null = null
      ) => {
        const ruins = walls?.ruins ?? 0
        const standing = from.cities - ruins
        return listAnd([
          ...(from.settlements
            ? [`${terms.settlement.count(from.settlements)} (${points(from.settlements)})`]
            : []),
          ...(standing ? [`${terms.city.count(standing / 2)} (${points(standing)})`] : []),
          ...(ruins ? [`${terms.ruin.count(ruins)} (${points(ruins)})`] : []),
          ...(from.longest_road
            ? [`${terms.longest_road.title} (${points(from.longest_road)})`]
            : []),
          ...(from.largest_army
            ? [`${terms.largest_army.title} (${points(from.largest_army)})`]
            : []),
          ...(from.victory_point_cards
            ? [
                `${count(from.victory_point_cards, { one: 'carta', other: 'cartas' })} de ${terms.victory_point.one}`,
              ]
            : []),
          ...(walls
            ? wallsGave(walls)
            : from.expansion
              ? [`la expansión (${points(from.expansion)})`]
              : []),
        ])
      },
    },

    progress: {
      title: 'Puntos por turno',
      hint: `Aquí las cartas de ${terms.victory_point.one} aparecen al final, cuando se muestran.`,
      slider: 'Turno de la gráfica',
      start: terms.setup.title,
      turn: (turn: number) => `Turno ${number(turn)}`,
      /** The whole position of the slider, for a screen reader. */
      at: (turn: string, all: { name: string; points: number }[]) =>
        `${turn}: ${listAnd(all.map(player => `${player.name} ${points(player.points)}`))}`,
      replayFrom: 'Ver desde aquí',
      replayFromTurn: (turn: string) => `Ver la repetición desde aquí: ${turn}`,
      table: 'Ver los puntos en una tabla',
      turnColumn: 'Turno',
    },

    dice: {
      title: 'Los dados',
      rolls: (value: number) => count(value, { one: 'tirada', other: 'tiradas' }),
      result: (total: number, rolled: number, expected: string) =>
        `${total}: salió ${times(rolled)}. Lo esperable era ${expected}.`,
      expected: 'Lo esperable con esa cantidad de tiradas',
    },

    received: {
      title: 'Cartas recibidas',
      hint: 'Sin contar robos ni cambios.',
      resource: terms.resource.title,
      source: 'Por qué',
      total: 'Total',
      starting: 'Al empezar',
      produced: 'Por los dados',
      producedWalls: `Por los dados, los talleres y los ${terms.action_card.many}`,
      year_of_plenty: `Con ${terms.year_of_plenty.one}`,
      monopoly: `Con ${terms.monopoly.one}`,
    },

    /** Only after a game with Murallas. */
    walls: {
      title: `${terms.city.titleMany} y ${terms.raid.one}`,
      what: 'Al final',
      laurels: 'Laureles',
      landmarks: terms.landmark.titleMany,
      thriving: `${terms.city.titleMany} prósperas`,
      ruins: terms.ruin.titleMany,
    },

    moved: {
      title: 'Robos, descartes y cambios',
      what: 'Cartas',
      stolen: 'Robadas a otros',
      lost: `Perdidas por ${terms.robber.the}`,
      lostToMonopoly: `Perdidas por ${terms.monopoly.one}`,
      discarded: 'Descartadas por un 7',
      playerTrades: 'Cambios con jugadores',
      supplyTrades: `Cambios con ${terms.supply.the}`,
      given: 'Entregadas en cambios',
      got: 'Recibidas en cambios',
    },

    replay: {
      title: 'Repetición de la partida',
      loading: 'Cargando la repetición…',
      back: 'Volver al resumen',
      controls: 'Controles de la repetición',
      play: 'Reproducir',
      pause: 'Pausar',
      again: 'Ver otra vez',
      previousMove: 'Jugada anterior',
      nextMove: 'Jugada siguiente',
      previousTurn: 'Turno anterior',
      nextTurn: 'Turno siguiente',
      position: 'Jugada',
      move: (seq: number, last: number) => `Jugada ${number(seq)} de ${number(last)}`,
      speed: (value: number) => `Velocidad: ${number(value)}×. Cambiar`,
      times: (value: number) => `${number(value)}×`,
      turn: 'Ir a un turno',
      start: terms.setup.title,
      turnOf: (turn: number, name: string) => `Turno ${number(turn)}: ${name}`,
      beginning: 'La partida está por empezar.',
      buffering: 'Cargando más jugadas…',
      stalled: 'No cargó el resto de la partida. Revisa tu conexión.',
      keys: 'Teclado: espacio para reproducir, flechas para cada jugada, Re Pág y Av Pág para cada turno.',
      now: 'Qué pasó en esta jugada',
    },

    /** Why there is nothing to show, by error code. */
    problem: {
      replay_not_available: {
        title: 'Esta partida ya no se puede repetir',
        description:
          'No podemos mostrarla exactamente como fue, ni tampoco sus números. El resultado sigue guardado.',
      },
      game_not_finished: {
        title: 'Esta partida no tiene resumen',
        description: 'Todavía se está jugando, o se detuvo sin que nadie ganara.',
      },
      not_found: {
        title: 'No encontramos esta partida',
        description:
          'Puede que el enlace esté mal, o que sea una partida privada de otras personas.',
      },
      failed: 'No cargó la partida',
    },

    rematch: {
      action: 'Pedir la revancha',
      /** Somebody has asked already. */
      open: 'Ya hay una sala abierta para la revancha.',
      failed: 'No pudimos abrir la sala de la revancha',
    },
  }
}
