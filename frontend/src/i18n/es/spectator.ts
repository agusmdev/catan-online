import { count, number } from '../format'
import type { Terms } from '../terms'

const time = (seconds: number) =>
  seconds % 60 === 0
    ? count(seconds / 60, { one: 'minuto', other: 'minutos' })
    : count(seconds, { one: 'segundo', other: 'segundos' })

const people = (value: number) => count(value, { one: 'persona mira', other: 'personas miran' })

/** Watching a game of a room without a seat. */
export const spectator = (_terms: Terms) => ({
  /** At the table, where the player's own actions would be. */
  table: {
    title: 'Estás mirando',
    delay: (seconds: number) => `Ves la partida con ${time(seconds)} de retraso.`,
    live: 'Ves la partida sin jugar.',
  },

  /** In the settings of the room. */
  setting: {
    label: 'Espectadores',
    allow: 'Permitir espectadores',
    on: (seconds: number, isPublic = false) =>
      `${isPublic ? 'Cualquiera' : 'Quien tenga el enlace'} puede mirar sin jugar. Ve todo con ${time(seconds)} de retraso y nunca las cartas.`,
    off: 'Nadie más puede ver la partida.',
    yes: 'Sí',
    no: 'No',
    failed: 'No pudimos cambiar los espectadores',
  },

  /** On the page of the invitation. */
  join: {
    justWatch: 'Solo mirar',
    startedTitle: (host: string) => `La partida de ${host} ya empezó`,
    started: 'No puedes entrar a jugar, pero sí mirarla.',
    action: 'Mirar la partida',
  },

  /** /mirar/<code>: until there is something to see. */
  wait: {
    tab: 'Mirar una partida',
    loading: 'Buscando la partida…',
    title: 'La partida todavía no empieza',
    text: (seconds: number) =>
      `Deja esta página abierta: se abre sola ${time(seconds)} después de que empiece.`,
    soonTitle: 'La partida ya empezó',
    soon: (seconds: number, left: number) =>
      `La verás con ${time(seconds)} de retraso, para que nadie pueda dar pistas. Falta: ${number(left)} s.`,
    home: 'Ir al inicio',
  },

  /** For the players, over the board. */
  watchers: {
    count: (value: number, seconds: number) =>
      value === 0
        ? 'Se permiten espectadores. Ahora no mira nadie.'
        : `${people(value)} con ${time(seconds)} de retraso`,
    title: 'Quién mira',
    text: (seconds: number) =>
      `Ven la partida con ${time(seconds)} de retraso y nunca las cartas de nadie.`,
    nobody: 'Ahora no mira nadie.',
    remove: 'Quitar',
    removeName: (name: string) => `Quitar a ${name}`,
    removeFailed: 'No pudimos quitar a esa persona',
    stop: 'No permitir más',
    stopTitle: '¿Que nadie más mire?',
    stopText:
      'Quienes miran dejan de ver la partida. No podrás permitirlo otra vez en esta partida.',
    stopConfirm: 'No permitir',
    stopCancel: 'Seguir así',
  },
})
