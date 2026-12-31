import { capitalize, listAnd, plural } from '../format'
import type { ResourceCode, Terms } from '../terms'
import { did, type Who } from './status'

/** The expansion Mareas: ships, islands and fairs. */
export const mareas = (terms: Terms) => ({
  name: 'Mareas',
  about: `Construye ${terms.ship.many}, cruza el agua y funda ${terms.settlement.many} en otras islas.`,
  scenario: 'Escenario',
  scenarios: {
    dos_orillas: {
      name: 'Dos orillas',
      about:
        'Una isla grande y, enfrente, una franja de tierras por poblar. Gana quien llega a 13.',
    },
  },
  choose: {
    own: (count: number) =>
      plural(count, {
        one: `${capitalize(terms.fair.the)} te da una carta: elige cuál`,
        other: `${capitalize(terms.fair.the)} te da ${count} cartas: elige una`,
      }),
    other: (names: string[]) =>
      `${listAnd(names)} ${plural(names.length, { one: 'elige', other: 'eligen' })} en ${terms.fair.the}`,
    take: (resource: ResourceCode) => `Tomar ${terms[resource].one}`,
  },
  ship: {
    name: terms.ship.title,
    ask: `Elige dónde va tu ${terms.ship.one}`,
    trial: `¿${capitalize(terms.ship.a)} aquí?`,
    confirm: 'Construir',
  },
  event: {
    ship_built: (who: Who) => `${did(who, 'Construiste', 'construyó')} ${terms.ship.a}.`,
    good_chosen: (who: Who, resource: ResourceCode) =>
      `${did(who, 'Tomaste', 'tomó')} ${terms[resource].one} de ${terms.fair.the}.`,
  },
})
