import { count, listOr, number } from '../format'
import type { CardCode, Terms } from '../terms'
import { resourceList } from './game'

type Amounts = Partial<Record<CardCode, number>>
type Cause = 'seven' | 'knight' | 'chase'

const cards = (value: number) => count(value, { one: 'carta', other: 'cartas' })

/** Moving the robber, stealing and discarding. */
export const robber = (terms: Terms) => ({
  discard: {
    why: (held: number, most: number) =>
      `Salió un 7 y tienes ${cards(held)}. Con más de ${number(most)}, devuelves la mitad${held % 2 ? ', redondeada hacia abajo,' : ''} a ${terms.supply.the}.`,
    pick: (value: number) => `Elige ${cards(value)}`,
    /** Fills the choice, and the player may still change it. */
    suggest: 'Elegir por mí',
    clear: 'Borrar',
    summary: (value: Amounts) => `Devuelves ${resourceList(terms, value)}.`,
    left: (value: number) => `Te falta elegir ${cards(value)}.`,
    confirm: (value: number) => `Descartar ${cards(value)}`,
    byTimer: (value: Amounts) => `Se acabó tu tiempo: descartaste ${resourceList(terms, value)}.`,
  },

  /** What everybody else sees while the game waits for somebody. */
  wait: {
    seven: 'Salió un 7',
    owes: (name: string, value: number) => `${name} descarta ${cards(value)}`,
    done: (name: string) => `${name} ya descartó`,
    you: 'ti',
    moves: (name: string, cause: Cause) =>
      cause === 'seven'
        ? `Salió un 7. ${name} mueve ${terms.robber.the}.`
        : cause === 'chase'
          ? `${name} ahuyentó ${terms.robber.toThe} y elige a dónde va.`
          : `${name} jugó ${terms.knight.a} y mueve ${terms.robber.the}.`,
    steals: (name: string, targets: string[]) =>
      `${name} elige a quién robarle: ${listOr(targets.map(target => `a ${target}`))}.`,
    bot: (name: string) => `Un bot juega por ${name}.`,
  },

  move: {
    ask: (cause: Cause) =>
      cause === 'seven'
        ? `Salió un 7. Toca a dónde va ${terms.robber.the}.`
        : cause === 'chase'
          ? `Ahuyentaste ${terms.robber.toThe}. Toca a dónde va.`
          : `Jugaste ${terms.knight.a}. Toca a dónde va ${terms.robber.the}.`,
    canSteal: 'Puedes robarle a',
    willSteal: 'Le robas a',
    /** The only rival there has no cards: nothing is stolen (R-ROB-5). */
    nothing: 'No tiene cartas:',
    nobody: 'Aquí no hay a quién robarle.',
  },

  steal: {
    ask: '¿A quién le robas una carta?',
    from: (name: string, value: number) => `Robar a ${name}, ${cards(value)}`,
    cards,
  },
})
