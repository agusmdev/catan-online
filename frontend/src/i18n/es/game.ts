import { listAnd, number, plural } from '../format'
import type { CardCode, Terms } from '../terms'

/** The game in progress: resources, pieces, cards, awards and turns. */
export const game = (terms: Terms) => ({
  /** By resource code. */
  resource: {
    wood: terms.wood.title,
    brick: terms.brick.title,
    wool: terms.wool.title,
    wheat: terms.wheat.title,
    ore: terms.ore.title,
    tile: terms.tile.title,
    ale: terms.ale.title,
    steel: terms.steel.title,
  },
  /** By piece code. */
  piece: {
    road: terms.road.title,
    settlement: terms.settlement.title,
    city: terms.city.title,
  },
  /** By development card code. */
  card: {
    knight: terms.knight.title,
    road_building: terms.road_building.title,
    year_of_plenty: terms.year_of_plenty.title,
    monopoly: terms.monopoly.title,
    victory_point: terms.victory_point.title,
  },
  /** By award code. */
  award: {
    longest_road: terms.longest_road.title,
    largest_army: terms.largest_army.title,
  },
  /** "2 de madera, 1 de lana y 3 de cereales" */
  resources: (amounts: Partial<Record<CardCode, number>>) => resourceList(terms, amounts),
  screen: gameScreen(terms),
})

/** The screen where people play: features/game/screen/. */
const gameScreen = (terms: Terms) => ({
  title: 'Partida',
  leave: 'Salir al inicio',
  /** The same arrow in a private game that goes on. */
  leaveKeepingSeat: 'Ir al inicio sin abandonar',
  actions: {
    label: 'Acciones',
    build: 'Construir',
    trade: 'Comerciar',
    cards: (value: number) => (value > 0 ? `Cartas (${number(value)})` : 'Cartas'),
    /** The cards of an expansion, by the name that it gives them. */
    own: (title: string, value: number) => (value > 0 ? `${title} (${number(value)})` : title),
    discard: 'Descartar',
  },
  players: 'Jugadores',
  rivals: 'Rivales',
  /** Only the word: the number beside it is larger. */
  points: (value: number) => plural(value, { one: 'punto', other: 'puntos' }),
  log: 'Qué pasó',
  bank: terms.supply.title,
  /** A development card, where its picture is beside the word. */
  card: 'Carta',
  tableTalk: 'La mesa',
  /** The help of an expansion. */
  guide: (expansion: string) => `Cómo se juega: ${expansion}`,
  /** By task. */
  discard: { title: 'Descarta la mitad' },
  trade: { title: 'Comerciar' },
  over: {
    youWon: '¡Ganaste la partida!',
    won: (name: string) => `${name} ganó la partida`,
    stopped: 'La partida se detuvo',
    stoppedHint: 'Nadie ganó. Estos son los puntos que se veían.',
    you: (name: string) => `${name} (tú)`,
    pointCards: (value: number) => `Con ${terms.victory_point.count(value)} en cartas`,
    rating: (before: number, after: number) => `Puntaje: ${number(before)} → ${number(after)}`,
    board: 'Ver el tablero',
    results: 'Ver resultados',
  },
  noRules: {
    text: 'No cargaron las ayudas del juego. Puedes tirar los dados y terminar tu turno.',
    reload: 'Recargar',
  },
  failed: {
    move: 'No se hizo la jugada',
    resume: 'No pudimos devolverte a la partida',
    /** Why a move did not count, by code. */
    why: {
      out_of_date: 'La partida avanzó antes. Mira el tablero y decide de nuevo.',
      bot_playing: 'Un bot juega por ti. Vuelve a jugar primero.',
      not_a_player: 'No juegas en esta partida.',
      game_finished: 'La partida ya terminó.',
      wrong_phase: 'Ahora no se puede hacer eso.',
      seat_may_not_act: 'Ahora le toca a otra persona.',
      nothing_left: 'Ya no quedan piezas o cartas de ese tipo.',
      card_not_playable: 'No puedes jugar esa carta ahora.',
      illegal_target: 'Eso ya no es posible. Mira el tablero.',
      not_enough_cards: 'No tienes las cartas que hacen falta.',
      supply_empty: `No quedan cartas de ese tipo en ${terms.supply.the}.`,
      gave_up: 'No recibimos respuesta. Mira el tablero antes de repetir la jugada.',
    },
    unknown: 'Algo salió mal. Intenta de nuevo.',
  },
})

const CARD_ORDER: CardCode[] = ['wood', 'brick', 'wool', 'wheat', 'ore', 'tile', 'ale', 'steel']

/** "2 de madera y 1 de lana", in the usual order and without the zeros. */
export function resourceList(terms: Terms, amounts: Partial<Record<CardCode, number>>) {
  return listAnd(
    CARD_ORDER.filter(code => amounts[code]).map(
      code => `${number(amounts[code] ?? 0)} de ${terms[code].one}`
    )
  )
}
