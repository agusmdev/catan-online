import { count, number } from '../format'
import type { Terms } from '../terms'

/** Friends: requests, the list and invitations. */
export const friends = (_terms: Terms) => ({
  title: 'Amigos',
  loading: 'Cargando tus amigos…',
  loadFailed: 'No pudimos cargar tus amigos',
  /** The link in the header, with how many people wait for an answer. */
  open: (waiting: number) =>
    waiting ? `Amigos, ${count(waiting, { one: 'aviso', other: 'avisos' })}` : 'Amigos',
  waiting: number,

  list: {
    title: 'Tus amigos',
    empty: {
      title: 'Todavía no tienes amigos aquí',
      text: 'Pásale tu código a alguien o escribe el suyo. También puedes agregar a quien juegue contigo.',
    },
    more: 'Mostrar más',
    presence: {
      online: 'En línea',
      in_room: 'En una sala',
      in_game: 'Jugando',
      offline: 'Sin conexión',
    },
  },

  requests: {
    received: 'Quieren ser tus amigos',
    sent: 'Esperan respuesta',
    accept: 'Aceptar',
    acceptName: (name: string) => `Aceptar a ${name}`,
    decline: 'Rechazar',
    declineName: (name: string) => `Rechazar a ${name}`,
    withdraw: 'Cancelar',
    withdrawName: (name: string) => `Cancelar la solicitud a ${name}`,
  },

  add: {
    title: 'Agrega a alguien',
    label: 'Su código de amigo',
    hint: 'Son 12 letras y números. Esa persona lo ve en esta misma página.',
    incomplete: 'Un código de amigo tiene 12 letras y números. Revísalo.',
    action: 'Enviar solicitud',
    sent: (name: string) => `Le enviamos tu solicitud a ${name}`,
    /** Next to somebody in a room or in the results of a game. */
    person: (name: string) => `Agregar a ${name} a tus amigos`,
    pending: 'Solicitud enviada',
  },

  code: {
    title: 'Tu código',
    text: 'Quien lo tenga puede enviarte una solicitud.',
    /** Read letter by letter by a screen reader. */
    spelled: (code: string) => `Tu código de amigo: ${[...code].join(' ')}`,
    copy: 'Copiar código',
    copied: 'Copiado',
    copyFailed: 'Tu navegador no nos deja copiar. Mantén presionado el código para copiarlo.',
    renew: 'Cambiar código',
    renewTitle: '¿Cambiar tu código de amigo?',
    renewText: 'El código de ahora deja de funcionar. Tus amigos siguen en tu lista.',
    keep: 'Dejar el de ahora',
  },

  remove: {
    action: (name: string) => `Quitar a ${name} de tus amigos`,
    title: (name: string) => `¿Quitar a ${name} de tus amigos?`,
    text: 'No le avisamos, pero ya no te verá en su lista. Durante 30 días solo tú podrás enviar otra solicitud.',
    confirm: 'Quitar',
    cancel: 'Seguir siendo amigos',
  },

  invitations: {
    title: 'Te invitan a jugar',
    from: (name: string) => `${name} te invita a su sala`,
    inside: (people: number, players: number) =>
      `${count(people, { one: 'persona', other: 'personas' })} en una sala para ${number(players)}.`,
    enter: 'Entrar',
    enterName: (name: string) => `Entrar a la sala de ${name}`,
    decline: 'Rechazar',
    declineName: (name: string) => `Rechazar la invitación de ${name}`,
    leavesRoom: 'Saldrás de la sala donde estás.',
    /** During a game nobody can enter a room. */
    playing: 'Podrás entrar cuando termine tu partida.',
    hide: 'Ocultar el aviso',
    more: (others: number) =>
      `Ver ${count(others, { one: 'invitación más', other: 'invitaciones más' })}`,
  },

  /** In a room: invite somebody from the list. */
  invite: {
    open: 'Invitar amigos',
    title: 'Invita a tus amigos',
    text: 'Les llega un aviso si están en línea. La invitación dura una hora.',
    action: 'Invitar',
    actionName: (name: string) => `Invitar a ${name}`,
    sent: 'Invitación enviada',
    inside: 'Ya está aquí',
    full: 'La sala está llena.',
    empty: {
      title: 'Aún no tienes amigos en tu lista',
      text: 'Agrégalos con su código. Mientras tanto, comparte el enlace de la sala.',
      action: 'Agregar amigos',
    },
  },

  news: {
    asked: (name: string) => `${name} te envió una solicitud de amistad`,
    added: (name: string) => `${name} ya está en tu lista de amigos`,
    see: 'Ver',
    /** In a game, on the button of the table talk or beside the turn. */
    inGame: (waiting: number) =>
      `Tienes ${count(waiting, { one: 'aviso de tus amigos', other: 'avisos de tus amigos' })}`,
    title: 'Avisos de tus amigos',
  },

  guest: {
    title: 'La lista de amigos necesita una cuenta',
    can: 'Sin cuenta puedes crear salas, entrar con un enlace o un código y pedir la revancha.',
    upgradeText: 'Crea una con Google. Conservas tu nombre y tus partidas.',
    /** In a room, under the link. */
    room: 'Con una cuenta también puedes invitar a los amigos de tu lista.',
    /** On the results of a game. */
    results: 'Con una cuenta conservas tus partidas y puedes agregar amigos.',
  },

  failed: {
    ask: 'No pudimos enviar la solicitud',
    answer: 'No pudimos guardar tu respuesta',
    remove: 'No pudimos quitar a esa persona',
    renew: 'No pudimos cambiar tu código',
    invite: 'No pudimos enviar la invitación',
    enter: 'No pudimos abrirte la sala',
  },
})
