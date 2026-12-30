import type { Terms } from '../terms'

/** Ranked games: what they mean, the search for opponents, and leaving one. */
export const matchmaking = (_terms: Terms) => ({
  /** On the home page. */
  start: {
    title: 'Juega por tu puntaje',
    text: 'Te buscamos rivales de un nivel parecido. Para jugar necesitas una cuenta.',
    action: 'Jugar una clasificatoria',
  },

  title: 'Partida clasificatoria',
  loading: 'Abriendo la búsqueda…',

  /** Before the search: what the player accepts. */
  rules: {
    title: 'Antes de empezar',
    rating: {
      title: 'Cuenta para tu puntaje',
      text: 'Sube o baja según el lugar en que termines y el puntaje de tus rivales.',
    },
    table: {
      title: 'Mesa de 4, con 90 segundos por turno',
      text: 'Si la espera se alarga, puede ser de 3. El tablero es variable y todos los rivales son personas.',
    },
    leaving: {
      title: 'Abandonar es perder',
      text: 'Si se corta tu conexión, tienes hasta un minuto para volver. Después un bot juega por ti y, si termina la partida en tu lugar, cuenta como derrota.',
    },
  },
  search: 'Buscar partida',
  searchFailed: 'No pudimos empezar la búsqueda',
  offline: 'Podrás buscar cuando vuelva la conexión.',

  room: {
    text: 'Estás en una sala. Si buscas partida, sales de ella.',
    open: 'Volver a la sala',
  },

  /** After abandoning ranked games again and again. */
  wait: {
    title: 'Todavía no puedes buscar partida',
    text: 'En los últimos 7 días abandonaste más de una partida clasificatoria. Por eso hay una espera, que crece cada vez que vuelve a pasar. Mientras tanto puedes jugar en salas privadas.',
    timer: 'Tiempo que falta',
    over: 'La espera terminó. Ya puedes buscar partida.',
  },

  /** Why the search ended without the player asking for it here. */
  ended: {
    lost: 'Pasaste más de un minuto sin conexión y perdiste tu lugar. Puedes buscar otra vez.',
    elsewhere: 'La búsqueda terminó desde otra pestaña u otro dispositivo.',
  },

  waiting: {
    title: 'Buscando rivales',
    timer: 'Tiempo de espera',
    you: 'Tú',
    seat: 'Libre',
    seatOptional: 'Opcional',
    near: 'Buscamos a tres personas con un puntaje cercano al tuyo. Con cada segundo ampliamos la búsqueda.',
    wide: 'Ampliamos la búsqueda: ya vale una mesa de 3, y también rivales con un puntaje más lejano.',
    anyone: 'Ya vale casi cualquier puntaje. Solo falta que llegue más gente.',
    stay: 'Deja abierta esta página: la partida se abre sola y empieza enseguida. Si vas a otra parte del juego, dejas de buscar.',
    keepsPlace:
      'Mientras tanto no podemos darte una partida. Guardamos tu lugar durante un minuto.',
    leave: 'Dejar de buscar',
    leaveFailed: 'No pudimos detener la búsqueda',
  },

  found: 'Encontramos rivales. Vamos a la mesa…',

  guest: {
    title: 'Necesitas una cuenta',
    text: 'Tu puntaje tiene que ser tuyo aunque cambies de dispositivo. Crea una cuenta con Google: conservas tu nombre y tus partidas, y vuelves aquí para buscar rivales.',
    action: 'Crear mi cuenta',
  },

  playing: {
    title: 'Tienes una partida en curso',
    text: 'Vuelve a la mesa antes de que un bot juegue por ti. Cuando termine, o si la abandonas, podrás buscar otra.',
    action: 'Ir a mi partida',
  },

  /** The server let this page go. The other reasons are in `connection`. */
  replaced: {
    title: 'Esta página se desconectó',
    description: 'Tienes el juego abierto en demasiadas pestañas. Cierra alguna o sigue aquí.',
    action: 'Seguir aquí',
  },
  home: 'Ir al inicio',

  /** The way out of a game that is going on. */
  leaveGame: {
    action: 'Abandonar la partida',
    title: '¿Abandonar la partida?',
    /** In a private game, where the arrow only goes home. */
    privateText:
      'Un bot juega por ti y ya no podrás volver. Los demás siguen la partida. Si solo quieres salir un momento, usa la flecha: conservas tu lugar.',
    /** The same with nobody but bots left: the game stops 10 minutes later (WS-AWAY-6). */
    privateAloneText:
      'Sin ti solo quedan bots, así que la partida se detiene y ya no podrás volver. Si solo quieres salir un momento, usa la flecha: tienes 10 minutos para volver.',
    text: 'Cuenta como derrota y pierdes puntaje. Un bot juega por ti hasta el final y ya no podrás volver.',
    confirm: 'Abandonar',
    cancel: 'Seguir jugando',
    failed: 'No pudimos sacarte de la partida',
    lost: 'Abandonaste la partida. Cuenta como derrota.',
    left: 'Abandonaste la partida.',
  },
})
