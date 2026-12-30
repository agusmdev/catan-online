import { capitalize, count, day, listAnd, placeNumber } from '../format'
import type { Terms } from '../terms'

/** The landing page and the signed-in home page. */
export const home = (terms: Terms) => ({
  landing: {
    /** Two sentences, one for each line. */
    title: ['La isla es pequeña.', 'Tus amigos también la quieren.'],
    lead: (appName: string) =>
      `${appName} es un juego de mesa medieval para 3 a 6 personas. Juntas ${terms.resource.many}, levantas ${terms.settlement.many} y negocias con todos. Gana quien llega primero a 10 puntos en su turno.`,
    description: (appName: string) =>
      `${appName} es un juego de mesa medieval en línea para 3 a 6 personas. Junta ${terms.resource.many}, levanta ${terms.settlement.many} y negocia con tus amigos.`,
    playAsGuest: 'Jugar sin cuenta',
    guestHint: 'Sin correo ni contraseña. Se juega en el navegador.',
    guestFailed: 'No pudimos empezar',
    board: `Un tablero de la partida: una isla de hexágonos con ${terms.settlement.many}, ${terms.city.many} y ${terms.road.many} de cuatro colores, rodeada de mar.`,

    turn: {
      title: 'Así va un turno',
      roll: {
        title: 'Tiras los dados',
        text: `Los terrenos con el número que sale dan ${terms.resource.many} a quien tenga ${terms.settlement.a} o ${terms.city.a} al lado. Con un 7 nadie recibe nada y ${terms.robber.the} cambia de lugar.`,
      },
      trade: {
        title: 'Haces un trato',
        text: `¿Te sobra ${terms.wool.one} y te falta ${terms.brick.one}? Propón un trato. Los demás también saben contar.`,
      },
      build: {
        title: 'Construyes',
        text: `${capitalize(terms.road.theMany)} abren paso. Cada ${terms.settlement.one} vale 1 punto y cada ${terms.city.one}, 2.`,
      },
    },

    friends: {
      title: 'Con tus amigos',
      text: 'Creas una sala privada y compartes el enlace. Quien lo abre entra a jugar, sin registrarse.',
    },
    ranked: {
      title: 'Por la clasificación',
      text: 'Las partidas clasificatorias cuentan para tu puntaje. Para jugarlas necesitas una cuenta.',
    },
  },

  greeting: (name: string) => `Hola, ${name}`,

  /** After "Jugar sin cuenta": the server gave a name, and here is where to change it. */
  welcome: {
    title: 'Ya estás dentro',
    text: 'Elige cómo te verán los demás. Puedes cambiarlo después en tu perfil.',
  },

  games: {
    loading: 'Cargando tus partidas…',
    loadFailed: 'No pudimos cargar tus partidas',
    open: 'Partidas en curso',
    recent: 'Últimas partidas',
    empty: {
      title: 'Todavía no tienes partidas',
      text: 'Aquí verás las que estén en curso y el resultado de las que termines.',
    },
    kind: { private: 'Partida en sala', ranked: 'Clasificatoria' },
    with: (names: string[]) => (names.length ? `Con ${listAnd(names)}` : 'Sin rivales todavía'),
    bots: (value: number) => count(value, { one: 'bot', other: 'bots' }),
    deletedPlayer: 'alguien que ya no está',
    created: (iso: string) => `Creada el ${day(iso)}`,
    finished: (iso: string) => `Terminó el ${day(iso)}`,
    lobby: 'En la sala',
    yourTurn: 'Te toca',
    waiting: 'Esperando',
    won: 'Ganaste',
    place: placeNumber,
    abandoned: 'Abandonaste',
    aborted: 'Sin ganador',
    points: (value: number) => count(value, { one: 'punto', other: 'puntos' }),
  },

  settings: 'Ajustes',
})
