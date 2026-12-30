import { capitalize, count, day, month, number, placeNumber } from '../format'
import type { Terms } from '../terms'

const games = (value: number) => count(value, { one: 'partida', other: 'partidas' })

/** Ratings, the leaderboard and the match history. */
export const ranking = (_terms: Terms) => ({
  title: 'Clasificación',
  lead: 'Quién manda en las partidas clasificatorias.',
  loading: 'Cargando la clasificación…',
  loadFailed: 'No pudimos cargar la clasificación',
  more: 'Ver más jugadores',
  moreFailed: 'No pudimos cargar más jugadores',
  empty: {
    title: 'La lista está en blanco',
    text: 'Aquí aparecen los jugadores que ya terminaron suficientes partidas clasificatorias.',
  },
  place: (place: number) => `Puesto ${number(place)}`,
  /** For screen readers, before the number of a rating. */
  rating: 'Puntaje:',
  you: 'Tú',
  record: (played: number, wins: number) =>
    `${games(played)} · ${count(wins, { one: 'victoria', other: 'victorias' })}`,

  standing: {
    yours: 'Tu puntaje',
    theirs: 'Puntaje',
    loading: 'Cargando el puntaje…',
    loadFailed: 'No pudimos cargar el puntaje',
    none: 'Sin puntaje',
    yoursNone: 'Lo tendrás cuando termines tu primera partida clasificatoria.',
    theirsNone: 'Todavía no terminó ninguna partida clasificatoria.',
    needed: (needed: number) =>
      `Te ${needed === 1 ? 'falta' : 'faltan'} ${count(needed, {
        one: 'partida clasificatoria',
        other: 'partidas clasificatorias',
      })} para entrar en la clasificación.`,
    theirsNeeded: 'Todavía no está en la clasificación.',
    progress: 'Partidas para entrar en la clasificación',
    lastChange: 'en la última clasificatoria',
    history: 'Ver tu historial',
    leaderboard: 'Ver la clasificación',
  },

  guest: {
    title: 'Juega por un puesto',
    text: 'Las partidas clasificatorias necesitan una cuenta. Créala con Google y conservas tu nombre y tus partidas.',
    action: 'Crear mi cuenta',
  },

  change: {
    up: (points: number) => `Subió ${number(points)}`,
    down: (points: number) => `Bajó ${number(points)}`,
    same: 'Sin cambio',
  },

  matches: {
    title: 'Historial',
    yours: 'Tu historial',
    of: (name: string) => `Historial de ${name}`,
    loading: 'Cargando las partidas…',
    loadFailed: 'No pudimos cargar las partidas',
    notFound: {
      title: 'No encontramos a esta persona',
      text: 'La dirección está mal escrita o la cuenta ya no existe.',
    },
    empty: {
      title: 'Todavía no hay partidas',
      yours: 'Cada partida que termines quedará anotada aquí.',
      theirs: 'Aquí verás sus partidas clasificatorias y las que jueguen contigo.',
    },
    more: 'Ver partidas anteriores',
    moreFailed: 'No pudimos cargar más partidas',
    month: (iso: string) => capitalize(month(iso)),
    kind: { private: 'Partida en sala', ranked: 'Clasificatoria' },
    won: { yours: 'Ganaste', theirs: 'Ganó' },
    place: placeNumber,
    abandoned: { yours: 'Abandonaste', theirs: 'Abandonó' },
    replaced: 'Terminó un bot',
    players: 'Jugadores',
    /** The two pages of a finished game. `label` says which game, for screen readers. */
    summary: { action: 'Resumen', label: (iso: string) => `Resumen de la partida del ${day(iso)}` },
    replay: {
      action: 'Repetición',
      label: (iso: string) => `Repetición de la partida del ${day(iso)}`,
    },
    bot: 'Bot',
    deletedPlayer: 'Alguien que ya no está',
    winner: 'Ganó',
    points: (value: number) => count(value, { one: 'punto', other: 'puntos' }),
  },
})
