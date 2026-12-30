/** The live connection: what a room or a game says when it is not simply working. */
export const connection = {
  /** Calm notes over a screen that stays. By the state of the connection. */
  note: {
    connecting: 'Conectando…',
    reconnecting: 'Se cortó la conexión. Estamos volviendo a conectarte.',
    restarting: 'Hacemos una pausa corta. Volvemos en unos segundos.',
  },
  /** The button beside those notes. */
  connectNow: 'Conectar ahora',
  loadingGame: 'Preparando la mesa…',
  /** Full screens: only the player can go on. */
  replaced: {
    title: 'Estás jugando en otro lugar',
    description: 'Abriste esta partida en otra pestaña o en otro dispositivo.',
    action: 'Jugar aquí',
  },
  stopped: {
    title: 'Se cerró la conexión',
    description: 'Esta página ya no recibe la partida. Conéctate de nuevo para seguir.',
    action: 'Conectar de nuevo',
  },
  outdated: {
    title: 'Hay una versión nueva',
    description: 'Recarga la página para seguir jugando.',
    action: 'Recargar',
  },
  /** The same title and button in a small note, while the game goes on. */
  outdatedNote: {
    description: 'Puedes seguir jugando. Al recargar vuelven las ayudas para elegir jugadas.',
    later: 'Ahora no',
  },
  gameNotFound: {
    title: 'No encontramos esta partida',
    description: 'Es posible que el enlace esté mal escrito o que no puedas verla.',
    action: 'Intentar de nuevo',
  },
  /** The host took out this person, or everybody who watched. The page cannot tell which. */
  watchingEnded: {
    title: 'Ya no puedes mirar esta partida',
    description: 'Quien dirige la sala ya no te deja mirarla.',
    action: 'Intentar de nuevo',
  },
  /** The developer page /dev/partida. */
  dev: {
    title: 'Conexión y pantalla de partida',
    script: 'Lo que pasa, en orden (JSON)',
    invalid: 'Esto no es una lista JSON.',
    trace: 'Lo que hace la conexión',
    state: 'Estado final',
    show: 'Ver la pantalla',
  },
}
