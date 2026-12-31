import { count, listAnd, number, plural } from '../format'
import type { Terms } from '../terms'

const seconds = (value: number) =>
  value % 60 === 0
    ? count(value / 60, { one: 'minuto', other: 'minutos' })
    : count(value, { one: 'segundo', other: 'segundos' })

/** Rooms: create one, invite, take a seat, start. */
export const room = (_terms: Terms) => ({
  /** On the home page: create a room, or type a code. */
  start: {
    create: {
      title: 'Crea una sala',
      text: 'Se abre al momento y dentro eliges cómo se juega. Si esperabas en otra sala, sales de ella.',
      action: 'Crear sala',
      failed: 'No pudimos crear la sala',
    },
    join: {
      title: '¿Te pasaron un código?',
      label: 'Código de la sala',
      hint: 'Son 8 letras y números. También puedes pegar el enlace o el mensaje entero.',
      action: 'Buscar',
      incomplete: 'Aquí no hay un código de 8 letras y números. Revísalo o pega el enlace.',
    },
  },

  /** Rooms that everybody finds. */
  public: {
    /** In the settings of the room. */
    setting: {
      label: 'Sala pública',
      allow: 'Sala pública',
      on: 'Aparece en la lista de salas públicas y cualquiera puede entrar mientras haya lugar.',
      off: 'Solo entra quien tenga el enlace o el código.',
      yes: 'Sí',
      no: 'No',
      failed: 'No pudimos cambiar si la sala es pública',
    },
    /** On the home page. */
    list: {
      title: 'Salas públicas',
      loading: 'Buscando salas públicas…',
      loadFailed: 'No pudimos cargar las salas públicas',
      empty: 'Ahora no hay ninguna abierta. Crea una sala y márcala como pública en sus ajustes.',
      toJoin: 'Para jugar',
      toWatch: 'Para mirar',
      more: 'Ver más salas',
      free: (free: number, all: number) =>
        `${count(free, { one: 'lugar libre', other: 'lugares libres' })} de ${number(all)}`,
      playing: (people: number, bots: number) =>
        listAnd([
          count(people, { one: 'persona', other: 'personas' }),
          ...(bots ? [count(bots, { one: 'bot', other: 'bots' })] : []),
        ]),
      board: { variable: 'Tablero variable', fixed: 'Tablero para principiantes' },
      time: (time: string) => `${time} por turno`,
      noTime: 'Sin límite de tiempo',
    },
  },

  /** /unirse/<code>: what a friend sees first. */
  join: {
    title: 'Te invitaron a una sala',
    /** With the names of the people inside, once they are known. */
    invitedBy: (host: string) => `${host} te invita a su sala`,
    alone: 'Todavía no entró nadie más.',
    inside: (names: string[]) =>
      `${plural(names.length, { one: 'También está', other: 'También están' })} ${listAnd(names)}.`,
    code: (code: string) => `Código ${code}`,
    as: (name: string) => `Entrarás como ${name}.`,
    leavesOther: 'Si ya estabas en otra sala, saldrás de ella.',
    action: 'Entrar a la sala',
  },

  title: (host: string) => `Sala de ${host}`,
  yourTitle: 'Tu sala',
  /** The browser's tab, for everybody. */
  tab: 'Sala',
  loading: 'Abriendo la sala…',

  invite: {
    title: 'Invita a tus amigos',
    text: 'Quien abra el enlace puede entrar, también sin cuenta.',
    code: 'Código para dictar',
    /** Read letter by letter by a screen reader. */
    spelled: (code: string) => `Código de la sala: ${[...code].join(' ')}`,
    copyLink: 'Copiar enlace',
    copyCode: 'Copiar código',
    share: 'Compartir',
    copied: 'Copiado',
    copyFailed: 'Tu navegador no nos deja copiar. Copia tú este enlace:',
    message: (appName: string) => `Juguemos a ${appName}. Entra a mi sala:`,
    full: 'La sala está llena: nadie más puede entrar.',
  },

  seats: {
    title: 'La mesa',
    order: 'Se juega en este orden. Los dados deciden quién empieza.',
    number: (seat: number) => `Lugar ${number(seat + 1)}`,
    you: 'Tú',
    guest: 'Sin cuenta',
    host: 'Dirige la sala',
    unnamed: 'Jugador',
    bot: (level: string) => `Bot ${level}`,
    empty: 'Lugar libre',
    sit: 'Sentarme aquí',
    sitAt: (seat: number) => `Sentarme en el lugar ${number(seat + 1)}`,
    addBot: 'Poner un bot',
    addBotAt: (seat: number) => `Poner un bot en el lugar ${number(seat + 1)}`,
    removeBot: 'Quitar bot',
    removeBotAt: (seat: number) => `Quitar el bot del lugar ${number(seat + 1)}`,
    /** Two people with the same name. */
    withSeat: (name: string, seat: number) => `${name} (lugar ${number(seat + 1)})`,
    ready: 'Ya confirmó',
    notReady: 'Sin confirmar',
    offline: 'Sin conexión',
    options: (name: string) => `Opciones para ${name}`,
    makeHost: 'Que dirija la sala',
    hostGiven: (name: string) => `${name} dirige la sala ahora`,
    hostIsYou: 'Ahora diriges tú la sala',
    remove: 'Quitar de la sala',
  },

  removing: {
    title: (name: string) => `¿Quitar a ${name} de la sala?`,
    text: 'Su lugar queda libre. Solo podrá volver si tú lo permites.',
    confirm: 'Quitar',
    cancel: 'Dejar en la sala',
  },

  /** Under the seats, for the host. */
  removed: {
    title: 'Fuera de la sala',
    text: 'Nadie de esta lista puede volver a entrar si no lo permites.',
    letBack: 'Dejar que vuelva',
    letBackName: (name: string) => `Dejar que ${name} vuelva a entrar`,
  },

  colour: {
    title: 'Tu color',
    /** In one's own seat. It leads to the shields, which are below. */
    choose: 'Elige tu color',
    none: 'Elige uno o te damos uno libre al empezar.',
    names: {
      blue: 'Azul',
      red: 'Rojo',
      orange: 'Naranja',
      white: 'Blanco',
      green: 'Verde',
      brown: 'Marrón',
    },
    unset: 'Sin color',
    takenBy: (colour: string, name: string) => `${colour}, lo tiene ${name}`,
    /** Under the shields: who has the colours that cannot be chosen. */
    taken: (list: string[]) => `${listAnd(list)}.`,
    takenItem: (name: string, colour: string) => `${name} tiene el ${colour.toLowerCase()}`,
    noWhite: 'El blanco no se usa en el tablero para principiantes con 3 jugadores.',
  },

  settings: {
    expansion: {
      label: 'Expansión',
      none: 'Juego base',
      noneText: 'Las reglas de siempre, sin piezas nuevas.',
      guide: 'Cómo se juega esta expansión',
    },
    title: 'Cómo se juega',
    hostOnly: 'Solo puede cambiarlo quien dirige la sala.',
    resets: 'Si cambias algo, todos tendrán que confirmar otra vez.',
    board: {
      label: 'Tablero',
      variable: 'Variable',
      variableText: 'La isla se arma al azar en cada partida.',
      fixed: 'Para principiantes',
      fixedText: 'Para aprender: siempre es igual y las primeras piezas ya están puestas.',
      largeText: 'Con 5 o 6 jugadores la isla es más grande y siempre se arma al azar.',
    },
    players: {
      label: 'Jugadores',
      text: 'Pueden jugar de 3 a 6.',
      large:
        'En cada turno también juega la pareja: quien está tres lugares después construye y comercia con el banco, sin tirar los dados.',
      exactly: (value: number) => `Este escenario es solo para ${number(value)}.`,
      count: (value: number) => number(value),
      tooMany: (people: number) =>
        `Ya son ${number(people)}. Para jugar con menos lugares, primero tiene que irse alguien.`,
    },
    time: {
      label: 'Tiempo por turno',
      text: 'Cuando se acaba, el juego hace una jugada por ti.',
      none: 'Sin límite',
      noneText: 'Cada quien se toma el tiempo que quiera.',
      value: seconds,
    },
    bots: {
      label: 'Bots',
      text: 'Se ponen en los lugares libres y ceden el suyo a quien entre. Todos juegan con el mismo nivel.',
      off: 'Todos los lugares son para personas.',
      allow: 'Permitir bots',
      summary: (level: string) => `Sí, nivel ${level}`,
      none: 'No',
      level: 'Nivel de los bots',
      levels: { easy: 'fácil', medium: 'medio', hard: 'difícil' },
      levelOptions: { easy: 'Fácil', medium: 'Medio', hard: 'Difícil' },
    },
  },

  ready: {
    action: 'Confirmar',
    undo: 'Todavía no',
    ask: 'Confirma cuando quieras empezar.',
    waitingHost: (host: string) => `Todo listo. ${host} empieza la partida.`,
    waiting: (missing: string) => `Ya confirmaste. ${missing}`,
  },

  begin: {
    action: 'Empezar partida',
    ready: 'Están todos. Empieza cuando quieras.',
    readyWithBots: (value: number) =>
      `Están todos, con ${count(value, { one: 'bot', other: 'bots' })}. Empieza cuando quieras.`,
    emptySeats: (value: number) =>
      `${plural(value, { one: 'Falta', other: 'Faltan' })} ${count(value, { one: 'jugador', other: 'jugadores' })}.`,
    notReady: (names: string[]) =>
      `${plural(names.length, { one: 'Falta', other: 'Faltan' })} confirmar: ${listAnd(names)}.`,
    invite: 'Comparte el enlace de invitación.',
    inviteOrBot: 'Comparte el enlace o pon bots en los lugares libres.',
    opening: 'La partida empezó. Vamos a la mesa…',
  },

  leave: {
    action: 'Salir de la sala',
    hostNote: 'Si sales, otra persona pasa a dirigirla.',
  },
  close: {
    action: 'Cerrar la sala',
    title: '¿Cerrar la sala para todos?',
    text: 'Todos salen y el enlace deja de funcionar.',
    confirm: 'Cerrar para todos',
    cancel: 'Seguir en la sala',
  },

  /** When a change does not go through. */
  failed: {
    seat: 'No pudimos cambiarte de lugar',
    colour: 'No pudimos cambiar tu color',
    ready: 'No pudimos avisar a los demás',
    settings: 'No pudimos cambiar los ajustes',
    host: 'No pudimos cambiar a quien dirige la sala',
    addBot: 'No pudimos poner el bot',
    removeBot: 'No pudimos quitar el bot',
    remove: 'No pudimos quitar a esa persona',
    letBack: 'No pudimos permitir que vuelva',
    start: 'No pudimos empezar la partida',
    leave: 'No pudimos sacarte de la sala',
    close: 'No pudimos cerrar la sala',
  },

  /** Full screens: what happened and a way on. */
  end: {
    home: 'Ir al inicio',
    create: 'Crear una sala',
    back: 'Volver a entrar',
    retry: 'Intentar de nuevo',
    enterCode: 'Escribir otro código',
    openGame: 'Ir a mi partida',
    notFound: {
      title: 'No estás en esta sala',
      text: 'Para entrar necesitas el enlace de invitación o el código. Pídeselo a quien la creó.',
    },
    left: { title: 'Saliste de la sala', text: 'Mientras siga abierta puedes volver a entrar.' },
    removed: {
      title: 'Te quitaron de la sala',
      text: 'Quien la dirige liberó tu lugar. Si fue un error, pídele que te deje volver a entrar.',
    },
    closed: {
      title: 'La sala se cerró',
      text: 'El enlace ya no funciona. Puedes crear otra sala e invitar a los mismos amigos.',
    },
    gone: {
      title: 'Ya no estás en esta sala',
      text: 'La cerraron o te quitaron de ella. Prueba a entrar otra vez con el código.',
    },
    wrongCode: {
      title: 'Ese código no abre ninguna sala',
      text: 'Revisa que esté completo. Si la sala se cerró, pide un enlace nuevo.',
    },
    full: {
      title: 'La sala está llena',
      text: 'Pide que te hagan un lugar e intenta de nuevo, o crea la tuya.',
    },
    started: {
      title: 'La partida ya empezó',
      text: 'No se puede entrar a mitad de una partida. Espera a la próxima o crea tu sala.',
    },
    noSpectators: {
      title: 'Esta partida no se puede mirar',
      text: 'Quien dirige la sala no permite espectadores.',
    },
    crowded: {
      title: 'Ya mira demasiada gente',
      text: 'Cuando alguien se vaya podrás mirar tú. Intenta de nuevo en un rato.',
    },
    playing: {
      title: 'Ya estás en una partida',
      text: 'Termínala o abandónala desde la mesa antes de entrar a otra sala.',
    },
    tooMany: {
      title: 'Demasiados intentos',
      text: 'Se probaron demasiados códigos equivocados. Intenta de nuevo en una hora.',
    },
    failed: { title: 'No pudimos abrir la sala' },
  },
})
