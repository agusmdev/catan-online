import { capitalize, count, listOr, number, plural } from '../format'
import type { CardCode, Terms } from '../terms'
import { resourceList } from './game'

type Amounts = Partial<Record<CardCode, number>>
type Buildable = 'road' | 'settlement' | 'city' | 'development'
type Playable = 'knight' | 'road_building' | 'year_of_plenty' | 'monopoly'

const cards = (value: number) => count(value, { one: 'carta', other: 'cartas' })

/** What I hold, what I can buy and the development cards I can play. */
export const hand = (terms: Terms) => ({
  /** My resource cards. */
  title: 'Tu mano',
  total: cards,
  held: (resource: CardCode, value: number) => `${number(value)} de ${terms[resource].one}`,

  bank: {
    title: terms.supply.title,
    /** Never an exact number (O-VIEW-3). */
    level: { none: 'Ninguna', one: 'Una', two_or_more: '2 o más' },
    levelOf: (resource: CardCode, level: 'none' | 'one' | 'two_or_more') => {
      const amount = {
        none: 'no queda ninguna carta',
        one: 'queda una carta',
        two_or_more: 'quedan dos o más cartas',
      }
      return `${terms[resource].title}: ${amount[level]}.`
    },
    rate: (cards: number) => `${cards}:1`,
    rateOf: (rates: number[]) => `Puedes cambiar ${listOr(rates.map(String))} por 1.`,
    deck: (value: number) =>
      value === 0
        ? `Ya no quedan ${terms.development.many}.`
        : `${plural(value, { one: 'Queda', other: 'Quedan' })} ${terms.development.count(value)}.`,
    legend: 'Cartas que quedan y tu mejor cambio.',
  },

  buy: {
    title: 'Construir y comprar',
    /** The tab of what goes on the board, when an expansion has another beside it. */
    pieces: 'Piezas',
    action: {
      road: 'Construir',
      settlement: 'Construir',
      city: 'Construir',
      development: 'Comprar',
    },
    actionNamed: (item: Buildable) =>
      `${item === 'development' ? 'Comprar' : 'Construir'} ${terms[item].one}`,
    cancel: 'Cancelar',
    item: (item: Buildable) => terms[item].title,
    cost: (amounts: Amounts) => `Cuesta ${resourceList(terms, amounts)}.`,
    /** My own pieces, or the cards in the deck that everybody shares. */
    left: (item: Buildable, value: number) => {
      const verb = plural(value, { one: 'queda', other: 'quedan' })
      return `${item === 'development' ? capitalize(verb) : `Te ${verb}`} ${number(value)}`
    },
    missing: (amounts: Amounts) => {
      const total = Object.values(amounts).reduce((sum, value) => sum + value, 0)
      return `Te ${plural(total, { one: 'falta', other: 'faltan' })} ${resourceList(terms, amounts)}.`
    },
    noneLeft: (item: Buildable) =>
      item === 'development'
        ? `Ya no quedan ${terms.development.many}.`
        : `No te quedan ${terms[item].many}.`,
    noPlace: (item: Exclude<Buildable, 'development'>) =>
      item === 'city'
        ? `Para ${terms.city.a} hace falta ${terms.settlement.a} ${terms.settlement.agree('tuy')} en el tablero.`
        : `Ahora no tienes dónde poner ${terms[item].a}.`,
    /** The same for the pieces of an expansion, whatever they are called. */
    leftOfIt: (value: number) =>
      `Te ${plural(value, { one: 'queda', other: 'quedan' })} ${number(value)}`,
    noneLeftOfIt: 'Ya usaste todas las que tenías.',
    noPlaceForIt: 'Ahora no hay ningún lugar para esto.',
    notNowOrNoPlace: 'Ahora no te alcanza, o no hay ningún lugar para esto.',
    /** "Construir velero", from the button and the title of the row. */
    offerNamed: (action: string, name: string) =>
      `${action} ${name.charAt(0).toLocaleLowerCase('es')}${name.slice(1)}`,
    choosing: 'Elige el lugar en el tablero.',
    notNow: {
      first: 'Primero hay que tirar los dados para ver quién empieza.',
      setup: `Durante ${terms.setup.the} no se compra nada.`,
      roll: 'Primero tira los dados.',
      pending: 'Primero termina lo que está pendiente.',
      waiting: 'Podrás construir y comprar en tu turno.',
      finished: 'La partida terminó.',
    },
    confirm: {
      title: `¿Comprar ${terms.development.a}?`,
      description: (amounts: Amounts) =>
        `Pagas ${resourceList(terms, amounts)}. No podrás jugarla en este turno. Si es ${terms.victory_point.a}, cuenta desde ahora.`,
    },
  },

  development: {
    title: terms.development.titleMany,
    empty: `No tienes ${terms.development.many}.`,
    copies: (value: number) => `×${number(value)}`,
    copiesOf: (card: Playable | 'victory_point', value: number) => terms[card].count(value),
    name: (card: Playable | 'victory_point') => terms[card].title,
    effect: {
      knight: `Mueve ${terms.robber.the} y roba una carta.`,
      road_building: `Coloca 2 ${terms.road.many} gratis.`,
      year_of_plenty: `Elige 2 ${terms.resource.many} de ${terms.supply.the}, iguales o distintas.`,
      monopoly: `Elige una ${terms.resource.one}: los demás te dan todas sus cartas de ese tipo.`,
    },
    /** `secret`: until the end, when every player shows them. */
    victory: (value: number, secret: boolean) =>
      `${plural(value, { one: 'Suma', other: 'Suman' })} ${count(value, { one: 'punto', other: 'puntos' })}.${secret ? ' Solo tú lo sabes.' : ''}`,
    play: 'Jugar',
    playNamed: (card: Playable) => `Jugar ${terms[card].title}`,
    ready: 'Puedes jugarla ahora.',
    alsoNew: (value: number) =>
      `${number(value)} ${plural(value, { one: 'comprada', other: 'compradas' })} este turno.`,
    blocked: {
      bought: 'Comprada este turno. Podrás jugarla en tu próximo turno.',
      played: 'Ya jugaste una carta este turno.',
      pending: 'Primero termina lo que está pendiente.',
      waiting: 'Podrás jugarla en tu turno.',
      finished: 'La partida terminó.',
    },
  },

  /** The dialog before a card is spent. */
  play: {
    title: (card: Playable) => `¿Jugar ${terms[card].title}?`,
    spent: 'La carta se gasta. Solo puedes jugar una por turno.',
    cancel: 'Cancelar',
    noRoads: `No te quedan ${terms.road.many}: la carta no tendrá efecto.`,
    oneRoad: `Solo te queda 1 ${terms.road.one}: colocarás una.`,
    invention: {
      choose: (value: number) => `Elige ${cards(value)}`,
      short: `Solo queda 1 carta en ${terms.supply.the}.`,
      empty: `${capitalize(terms.supply.the)} no tiene cartas: la carta no tendrá efecto.`,
    },
    monopoly: `Elige una ${terms.resource.one}`,
  },

  picker: {
    chosen: (value: number, total: number) => `${number(value)} de ${number(total)}`,
    chosenLabel: (value: number, total: number) =>
      `${plural(value, { one: 'Elegida', other: 'Elegidas' })} ${number(value)} de ${number(total)}.`,
    available: (value: number) => `de ${number(value)}`,
    add: (resource: CardCode, chosen: number, available: number) =>
      `Agregar ${terms[resource].one}: ${number(chosen)} de ${number(available)}`,
    remove: (resource: CardCode) => `Quitar ${terms[resource].one}`,
  },
})
