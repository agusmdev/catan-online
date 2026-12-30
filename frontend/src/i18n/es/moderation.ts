import { day } from '../format'
import type { Terms } from '../terms'

/** Reports and blocks. */
export const moderation = (_terms: Terms) => ({
  /** The button that opens what one can do about a person. */
  options: (name: string) => `Opciones para ${name}`,
  history: 'Ver su historial',

  block: {
    action: 'Bloquear',
    title: (name: string) => `¿Bloquear a ${name}?`,
    text: 'Si son amigos, dejan de serlo. Ya no verás sus solicitudes de amistad, sus invitaciones ni lo que escriba en el chat, y en las clasificatorias te buscaremos otros rivales mientras haya. Una partida en curso sigue igual, y en una sala privada pueden volver a coincidir, también en la de otra persona. No le avisamos.',
    cancel: 'Cancelar',
    done: (name: string) => `Bloqueaste a ${name}`,
    failed: 'No pudimos bloquear a esta persona',
    /** Instead of the button. */
    guest: 'Para bloquear a alguien necesitas una cuenta. Puedes crearla en tu perfil.',
  },
  unblock: {
    action: 'Desbloquear',
    /** For screen readers, where there are several. */
    name: (name: string) => `Desbloquear a ${name}`,
    done: (name: string) => `Desbloqueaste a ${name}`,
    failed: 'No pudimos desbloquear a esta persona',
  },
  blocked: 'Bloqueaste a esta persona.',

  report: {
    action: 'Denunciar',
    title: (name: string) => `Denunciar a ${name}`,
    text: 'Una persona del equipo va a leer tu denuncia y revisar la partida. No le diremos a nadie que fuiste tú.',
    loading: 'Buscando las partidas que compartieron…',
    loadFailed: 'No pudimos cargar las partidas',
    noGame:
      'Solo puedes denunciar a alguien por una partida que compartieron. Si la dejaste antes del final, aparece aquí cuando termina.',
    /** After "Partida en sala, ", where a game that ended has its date. */
    running: (createdAt: string) => `en curso desde el ${day(createdAt)}`,
    game: '¿En qué partida?',
    reason: '¿Qué pasó?',
    chooseReason: 'Elige un motivo',
    reasons: {
      offensive_name: 'Su nombre es ofensivo',
      stalling: 'Alarga sus turnos a propósito',
      teaming: 'Se puso de acuerdo fuera del juego para favorecer a alguien',
      cheating: 'Hace trampa',
      chat: 'Molesta por el chat',
      reactions: 'Molesta con frases o gestos',
      other: 'Otro motivo',
    },
    details: 'Cuéntanos más (opcional)',
    tooLong: 'Escribe 500 caracteres como máximo',
    send: 'Enviar denuncia',
    sent: 'Recibimos tu denuncia',
    sentText: 'Una persona del equipo la va a leer.',
    /** Once for each person and game. */
    already: (name: string) => `Ya denunciaste a ${name} por esta partida`,
    alreadyText: 'Tu denuncia está guardada. No hace falta enviarla otra vez.',
    failed: 'No pudimos enviar tu denuncia',
  },

  /** On the home page, right after leaving a game for good. */
  justLeft: {
    title: 'La partida que dejaste',
    text: '¿Tuviste un problema con alguien? Desde aquí puedes denunciar o bloquear a esa persona.',
  },

  /** In the profile. */
  list: {
    title: 'Personas bloqueadas',
    text: 'No ves sus solicitudes de amistad, sus invitaciones ni lo que escriben en el chat. Si desbloqueas a alguien, no vuelven a ser amigos por eso.',
    empty: 'No bloqueaste a nadie.',
    loading: 'Cargando las personas bloqueadas…',
    loadFailed: 'No pudimos cargar las personas bloqueadas',
  },
})
