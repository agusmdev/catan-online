import { capitalize, listAnd, listOr, number, plural } from '../format'
import type { CardCode, Terms } from '../terms'
import { resourceList } from './game'

type Amounts = Partial<Record<CardCode, number>>

/** Trades with other players and with the supply. */
export const trade = (terms: Terms) => {
  const amounts = (value: Amounts) => resourceList(terms, value)
  const total = (value: Amounts) => Object.values(value).reduce((sum, amount) => sum + amount, 0)
  /** "falta 1 de madera", "faltan 2 de lana" */
  const lack = (value: Amounts) =>
    `${plural(total(value), { one: 'falta', other: 'faltan' })} ${amounts(value)}`

  return {
    /** Section titles. */
    withPlayers: terms.player_trade.title,
    withSupply: terms.supply_trade.title,
    /** "Das 2 de madera y recibes 1 de mineral." A side can be empty while the player builds the offer. */
    summary: (give: Amounts, receive: Amounts) => {
      const given = amounts(give)
      const received = amounts(receive)
      if (!given && !received) return 'No das ni recibes nada.'
      if (!given) return `No das nada y recibes ${received}.`
      if (!received) return `Das ${given} y no recibes nada.`
      return `Das ${given} y recibes ${received}.`
    },

    title: 'Comerciar',
    tabs: { players: 'Con jugadores', supply: `Con ${terms.supply.the}` },
    give: 'Das',
    receive: 'Recibes',
    /** For who only looks on. */
    gives: (name: string) => `${name} da`,
    receives: (name: string) => `${name} recibe`,
    open: 'Lo que propongan',

    /** Why nobody can trade now. */
    closed: {
      partner: 'En el turno de la pareja solo ella comercia, y solo con el banco.',
      first: 'Se comercia cuando se sepa quién empieza, después de tirar los dados.',
      setup: `Durante ${terms.setup.the} no se comercia.`,
      roll: 'Se comercia después de tirar los dados.',
      pending: 'Primero hay que terminar lo que está pendiente.',
      finished: 'La partida terminó.',
      noRules: 'Las ayudas del juego no cargaron. Recarga la página para comerciar.',
      noCards: 'No tienes cartas para proponer un trato.',
    },

    supply: {
      give: '¿Qué das?',
      receive: '¿Qué recibes?',
      rate: '¿A cuánto?',
      ratio: (rate: number) => `${number(rate)}:1`,
      held: (value: number) => `Tienes ${number(value)}`,
      left: { none: 'No queda', one: 'Queda 1', two_or_more: 'Hay' },
      /** Why the player has this rate. */
      why: (rate: number, resource: CardCode) => {
        if (rate === 2) return `Tu ${terms.port.one} de ${terms[resource].one}`
        return rate === 3 ? `Tu ${terms.port.one} 3:1` : 'Siempre'
      },
      option: (rate: number, reason: string, possible: boolean) =>
        `${number(rate)} por 1. ${reason}.${possible ? '' : ' No te alcanza.'}`,
      giveOption: (resource: CardCode, held: number, rate: number) =>
        `${terms[resource].title}: tienes ${number(held)}, cambias ${number(rate)} por 1`,
      getOption: (resource: CardCode, level: 'none' | 'one' | 'two_or_more') =>
        level === 'none'
          ? `${terms[resource].title}: no queda en ${terms.supply.the}`
          : terms[resource].title,
      /** `anyRate`: what every kind costs. `special`: those that cost less, such as with a 2:1 port. */
      nothing: (anyRate: number, special: { kind: CardCode; rate: number }[]) => {
        const needs = listOr([
          ...special.map(({ kind, rate }) => amounts({ [kind]: rate })),
          `${number(anyRate)} cartas iguales`,
        ])
        const hint = anyRate === 4 && !special.length ? `, o menos con un ${terms.port.one}` : ''
        return `Todavía no te alcanza: necesitas ${needs}${hint}.`
      },
      choose: 'Elige qué das y qué recibes.',
      swapFor: (give: Amounts, get: Amounts) => `Cambiar ${amounts(give)} por ${amounts(get)}`,
    },

    form: {
      hint: 'Deja un lado vacío para que te propongan.',
      looking: (value: Amounts) => `Los demás leerán: busco ${amounts(value)}.`,
      offering: (value: Amounts) => `Los demás leerán: ofrezco ${amounts(value)}.`,
      /** Only the player reads it. Nobody else is told. */
      bluff: (missing: Amounts) => `Te ${lack(missing)}. Puedes ofrecer igual: solo tú lo sabes.`,
      toAll: 'Todos ven tu oferta y tú eliges con quién cerrar.',
      bothSides: (resource: CardCode) =>
        `${capitalize(terms[resource].the)} no ${terms[resource].verb('puede', 'pueden')} estar en los dos lados.`,
      noMore: (resource: CardCode) => `No tienes más ${terms[resource].one}.`,
      offer: 'Ofrecer',
      replace: 'Reemplazar oferta',
      propose: 'Proponer',
      replaceProposal: 'Reemplazar propuesta',
      clear: 'Borrar',
      proposalNeeds: 'Una propuesta lleva cartas de los dos lados.',
      proposalHint: (name: string) => `Si ${name} acepta, el trato se cierra en el momento.`,
      quick: 'Con un toque',
      quickNamed: (give: Amounts, get: Amounts) =>
        `Proponer: recibes ${amounts(get)} y das ${amounts(give)}`,
      own: 'O arma otra',
    },

    offer: {
      yours: 'Tu oferta',
      makes: (name: string) => `${name} te ofrece un trato`,
      /** For who only looks on. */
      seen: (name: string) => `Oferta de ${name}`,
      accept: 'Aceptar',
      decline: 'Rechazar',
      other: 'Otra cosa',
      otherLabel: 'Proponer otra cosa',
      propose: 'Proponer',
      withdraw: 'Retirar oferta',
      edit: 'Editar',
      see: 'Ver',
      missing: (value: Amounts) => `Te ${lack(value)}.`,
      accepted: (name: string) => `Aceptaste. ${name} decide si cierra el trato.`,
      declined: 'Rechazaste esta oferta.',
      none: 'No hay ofertas abiertas.',
    },

    answers: {
      label: 'Respuestas',
      accepted: 'Acepta',
      declined: 'No acepta',
      thinking: 'Pensando…',
      waiting: 'Sin propuesta todavía',
      proposes: 'Propone otra cosa',
      /** Where there is room for one word. */
      proposesShort: 'Propone',
      you: 'Tú',
      close: 'Cerrar trato',
      closeWith: (name: string) => `Cerrar trato con ${name}`,
      cannot: (missing: Amounts) => `Te ${lack(missing)} para cerrarlo.`,
      /** One line over the board. */
      ready: (names: string[]) =>
        `${listAnd(names)} ${plural(names.length, { one: 'acepta', other: 'aceptan' })}`,
      proposal: (names: string[]) =>
        `${listAnd(names)} ${plural(names.length, { one: 'propone', other: 'proponen' })} un trato`,
      nobody: 'Nadie aceptó tu oferta',
      wait: 'Esperando respuestas',
    },

    proposal: {
      withdraw: 'Retirar propuesta',
      edit: 'Editar',
      note: (name: string) => `Le propusiste un trato a ${name}`,
    },

    /** Why something open is not there any more. Calm: nobody did anything wrong. */
    ended: {
      doneMine: (name: string, give: Amounts, get: Amounts) =>
        `Trato cerrado con ${name}: diste ${amounts(give)} y recibiste ${amounts(get)}.`,
      doneTheirs: (name: string, partner: string) => `${name} cerró el trato con ${partner}.`,
      withdrawn: (name: string) => `${name} retiró su oferta.`,
      movedOn: (name: string) => `${name} siguió con su turno. Las ofertas se cerraron.`,
      movedOnMine: 'Seguiste con tu turno. Las ofertas se cerraron.',
      turnOver: (name: string) => `Terminó el turno de ${name}. Las ofertas se cerraron.`,
      timeOver: 'Se acabó tu tiempo. Las ofertas se cerraron.',
    },

    /** The developer page /dev/tratos. */
    dev: { next: 'Siguiente suceso' },
  }
}
