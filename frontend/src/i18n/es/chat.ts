import { count } from '../format'

const unread = (value: number) =>
  count(value, { one: 'mensaje sin leer', other: 'mensajes sin leer' })

/** What people write to each other in a waiting room and in its game. */
export const chat = {
  title: 'Chat',
  /** The button that opens it. */
  open: (value: number) => (value > 0 ? `Chat. ${unread(value)}` : 'Chat'),
  messages: 'Mensajes',
  you: 'Tú',
  empty: 'Todavía no hay mensajes. Saluda a la mesa: solo te leen quienes juegan esta partida.',
  emptyRoom: 'Todavía no hay mensajes. Solo te leen quienes están en esta sala.',
  loading: 'Cargando los mensajes…',
  loadFailed: 'No pudimos cargar los mensajes.',
  write: 'Escribe un mensaje',
  send: 'Enviar',
  sendFailed: 'No se envió tu mensaje',
  /** Only a screen reader says it. */
  said: (name: string, text: string) => `${name} escribe: ${text}`,
}
