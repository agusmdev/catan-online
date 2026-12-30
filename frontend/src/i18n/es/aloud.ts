import { count } from '../format'
import type { ResourceCode, Terms } from '../terms'
import { resourceList } from './game'

type Amounts = Partial<Record<ResourceCode, number>>

/** What only a screen reader says during a game: features/game/aloud/. The rest is in `status.event`. */
export const aloud = (terms: Terms) => {
  const amounts = (value: Amounts) => resourceList(terms, value)
  return {
    yourTurn: 'Te toca.',
    theirTurn: (name: string) => `Le toca a ${name}.`,
    /** The roll of somebody else, without each die. */
    rolled: (name: string, sum: number) => `${name} sacó ${sum}.`,
    received: (value: Amounts) => `Recibiste ${amounts(value)}.`,
    receivedNothing: 'No recibiste cartas.',
    discard: (value: number) =>
      `Tienes que descartar ${count(value, { one: 'carta', other: 'cartas' })}.`,
    offer: (name: string, give: Amounts, get: Amounts) =>
      `${name} te ofrece ${amounts(give)} por ${amounts(get)}.`,
    /** An offer with one side open. */
    offerGives: (name: string, give: Amounts) =>
      `${name} ofrece ${amounts(give)} y espera propuestas.`,
    offerWants: (name: string, get: Amounts) =>
      `${name} busca ${amounts(get)} y espera propuestas.`,
    accepted: (name: string) => `${name} acepta tu oferta. Ya puedes cerrar el trato.`,
    declined: (name: string) => `${name} rechaza tu oferta.`,
    proposal: (name: string, give: Amounts, get: Amounts) =>
      `${name} te propone ${amounts(give)} por ${amounts(get)}.`,
    /** After a lost connection that was said. */
    online: 'Ya tienes conexión otra vez.',
    timeOver: 'Se acabó tu tiempo y el juego decidió por ti.',
    ending: (time: string) => `Se acaba tu tiempo: ${time}.`,
  }
}
