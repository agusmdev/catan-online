import type { t as Catalogue } from '../es'
import { capitalize } from '../format'
import type { Term } from '../terms'

/** What the learner reads in one step of features/tutorial/script.ts. */
export interface StepText {
  /** What happened, or the rule. */
  why: string
  /** The one thing to do now. `wide`: the shop is always beside the board. */
  task: string | ((wide: boolean) => string)
  /** After a legal move of the right kind that is not the one of the lesson. */
  hint?: string
  /** While the others play. */
  meanwhile?: string
}

/** Who learns, in the list of players. */
export const LEARNER = 'Aprendiz'

/** Two rivals that nobody plays. */
export const RIVALS = ['Elvira', 'Nuño'] as const

/**
 * The lesson. Not part of `t`: only the tutorial imports it, so no other page downloads it.
 * Every rule here is one of contracts/rules.md; its number is beside it. The dots under a number are
 * "puntitos", because "puntos" are what wins the game.
 */
export function lesson({ terms, game, hand, status, trade, tutorial }: typeof Catalogue) {
  const { road, settlement, city, robber, development, knight, supply, port, corner } = terms
  const { build, trade: tradeButton } = game.screen.actions
  const cards = game.screen.actions.cards(0)
  const [first, second] = RIVALS
  const corners = corner.many
  /** The shop has its own button where it is not always open. */
  const shop = (wide: boolean, item: Term) =>
    wide ? `En «${hand.buy.title}», construye ${item.a}` : `Toca ${build}, elige ${item.title}`

  return {
    /** A move of another kind. */
    otherMove: 'Eso lo harás en otro momento. Ahora, un paso a la vez:',
    /** A move while there is only something to read. */
    readFirst: `Todavía no. Cuando termines de leer, toca ${tutorial.next}.`,

    steps: {
      // R-COMP-3, R-WIN-1, R-WIN-2
      goal: {
        why: `La isla da ${terms.resource.many}. Con ellas construyes: cada ${settlement.one} vale 1 punto y cada ${city.one}, 2.`,
        task: 'Gana quien tiene 10 puntos en su turno.',
      },

      // R-SET-3, R-PROD-2, R-PROD-3, R-COMP-4
      first_settlement: {
        why: `${capitalize(settlement.a)} va en ${corner.a}, donde se juntan los terrenos. Cobra cuando los dados suman uno de sus números. Más puntitos: sale más.`,
        task: `Toca las 3 ${corners} ${corner.agree('marcad', 3)} y coloca donde sumes más puntitos.`,
        hint: `Ahí cobrarías menos seguido. Cuenta los puntitos: hay ${corner.a} con 12.`,
      },
      // R-SET-1, R-SET-4, R-BLD-4, R-TRADE-9
      first_road: {
        why: `Cada ${settlement.one} del comienzo lleva ${road.a} al lado. Desde ella seguirás construyendo.`,
        task: `Colócala hacia la costa más cercana, donde hay ${port.a} 3:1.`,
        hint: `También se puede, pero te aleja ${port.ofThe}. Prueba con la que va a la costa más cercana.`,
        // R-SET-2
        meanwhile: `Colocan ${first} y ${second}. La segunda vuelta va al revés, así que tú cierras.`,
      },
      // R-SET-6, R-BLD-6
      second_settlement: {
        why: `Este te da ya 1 carta por cada terreno que toca, salvo ${terms.desert.the}. Ningún ${settlement.one} va en ${corner.a} vecina a otra ocupada: es ${terms.distance_rule.the}.`,
        task: `Te faltan ${terms.brick.one} y ${terms.wool.one}: colócalo entre ${terms.forest.one}, ${terms.hills.one} y ${terms.pasture.one}.`,
        hint: `Ahí te faltaría ${terms.brick.one} o ${terms.wool.one}. Busca ${corner.the} que toca ${terms.forest.one}, ${terms.hills.one} y ${terms.pasture.one}.`,
      },
      // R-SET-4, R-SET-5, R-SET-6
      second_road: {
        why: `Recibiste ${game.resources({ wood: 1, brick: 1, wool: 1 })}. Lo que colocas al comienzo es gratis.`,
        task: `Coloca su ${road.one} en el lugar marcado.`,
      },

      // R-SET-7, R-TURN-1, R-PROD-1
      roll: {
        why: 'Empieza tu turno. Primero, los dados: su suma dice qué terrenos producen.',
        task: `Toca ${status.turn.roll}.`,
      },
      // R-PROD-2, R-PROD-3
      production: {
        why: `Salió 5. Tu ${settlement.one} toca ${terms.fields.the} del 5: recibes ${game.resources({ wheat: 1 })}. ${capitalize(city.a)} recibiría 2.`,
        task: 'Cobra cada persona que tenga una construcción en ese número, no solo quien tiró.',
      },
      // R-BLD-1, R-BLD-4
      road: {
        why: `${capitalize(road.a)} cuesta ${game.resources({ wood: 1, brick: 1 })}. Sigue a otra tuya o sale de una construcción tuya.`,
        task: wide => `${shop(wide, road)} y alarga la que va ${port.toThe} 3:1.`,
        hint: `Por ahí no llegas ${port.toThe}. Sigue la ${road.one} que ya va a la costa.`,
      },
      // R-TURN-4, R-TURN-5
      end_turn: {
        why: 'En tu turno construyes y comercias en el orden que quieras. Ahora te conviene guardar lo que queda.',
        task: `Toca ${status.turn.end}.`,
        meanwhile: `Juegan ${first} y ${second}. Si sale un número tuyo, tú también cobras.`,
      },

      // R-PROD-3
      roll_again: {
        why: `En los turnos de tus rivales salieron un 6 y un 11, y tú cobraste ${game.resources({ wood: 2 })}.`,
        task: 'Te toca: tira los dados.',
      },
      // R-TRADE-1, R-TRADE-2
      offer: {
        why: `Para otro ${settlement.one} te falta ${terms.brick.one} y te sobra ${terms.wood.one}. En tu turno puedes cambiar cartas con quien acepte.`,
        task: `Toca ${tradeButton}: das ${game.resources({ wood: 1 })} y recibes ${game.resources({ brick: 1 })}.`,
        hint: `Esa oferta también vale. Para la lección, da ${game.resources({ wood: 1 })} y recibe ${game.resources({ brick: 1 })}.`,
        meanwhile: 'Tus rivales lo piensan.',
      },
      // R-TRADE-2, R-TRADE-3
      close: {
        why: `${first} acepta y ${second} no. El cambio se hace cuando tú lo cierras.`,
        task: `Toca ${trade.answers.close}.`,
      },
      // R-BLD-1, R-BLD-5, R-WIN-1
      settlement: {
        why: `${capitalize(settlement.a)} cuesta ${game.resources({ wood: 1, brick: 1, wool: 1, wheat: 1 })}, y va donde llega ${road.a} tuya.`,
        task: wide => `${shop(wide, settlement)} y colócalo en ${port.the}.`,
        meanwhile: 'Ya tienes 3 puntos. Pasa una ronda y juntas más cartas.',
      },
      // R-TRADE-8, R-TRADE-9, R-TRADE-11
      supply: {
        why: `${capitalize(supply.the)} siempre cambia 4 cartas iguales por 1. Tu ${port.one} 3:1 te lo deja en 3.`,
        task: `Toca ${tradeButton} y «${trade.tabs.supply}»: das ${game.resources({ wood: 3 })} y recibes ${game.resources({ wheat: 1 })}.`,
        hint: `Ese cambio también vale, pero para ${city.a} te falta ${game.resources({ wheat: 1 })}. Da ${terms.wood.one}.`,
      },
      // R-BLD-1, R-BLD-7, R-PROD-3, R-WIN-1
      city: {
        why: `${capitalize(city.a)} cuesta ${game.resources({ wheat: 2, ore: 3 })}. Reemplaza un ${settlement.one} tuyo, cobra el doble y vale 2 puntos.`,
        task: wide => `${shop(wide, city)} y mejora el ${settlement.one} de 12 puntitos.`,
        hint: `Ese también puede crecer, pero el de 12 puntitos cobra más seguido.`,
        meanwhile: 'Ya tienes 4 puntos. Pasa otra ronda y juntas más cartas.',
      },

      // R-SEVEN-1
      seven: {
        why: `Tienes 8 cartas de ${terms.resource.many}. Más de 7 es un riesgo: ya verás por qué.`,
        task: 'Tira los dados.',
      },
      // R-PROD-1, R-SEVEN-1, R-SEVEN-3
      discard: {
        why: `Salió un 7: nadie cobra. Quien tiene más de 7 cartas devuelve la mitad, redondeada hacia abajo. A ti te tocan 4.`,
        task: `Descarta 4, pero guarda ${game.resources({ wool: 1, wheat: 1, ore: 1 })}.`,
        hint: `Guarda ${game.resources({ wool: 1, wheat: 1, ore: 1 })}: las usarás enseguida.`,
      },
      // R-ROB-1, R-ROB-2, R-PROD-2
      robber: {
        why: `Quien saca el 7 mueve ${robber.the} a otro terreno. Mientras esté ahí, ese terreno no produce.`,
        task: `Llévalo ${terms.pasture.toThe} del 8: ahí cobran tus dos rivales.`,
        hint: `Se puede, pero no te conviene. Busca ${terms.pasture.the} del 8, junto a tus dos rivales.`,
      },
      // R-ROB-3, R-ROB-4, R-ROB-7
      steal: {
        why: 'Ahora robas 1 carta al azar a un rival que tenga una construcción en ese terreno.',
        task: 'Elige a quién.',
      },

      // R-BLD-1, R-DEV-1, R-DEV-2
      buy: {
        why: `${capitalize(development.a)} cuesta ${game.resources({ wool: 1, wheat: 1, ore: 1 })}. Sale del mazo sin que sepas cuál es, y los demás no la ven.`,
        task: wide =>
          `${wide ? `En «${hand.buy.title}», compra` : `Toca ${build} y compra`} ${development.a}.`,
      },
      // R-DEV-4, R-DEV-6, R-COMP-6
      wait: {
        why: `Te tocó un ${knight.one}: no se juega en el turno en que lo compras. Otras cartas dan ${road.many}, ${terms.resource.many} o 1 punto secreto.`,
        task: `Toca ${status.turn.end}.`,
        meanwhile: `Juegan ${first} y ${second}.`,
      },
      // R-ROB-1, R-DEV-3, R-DEV-7, R-ROB-10
      knight: {
        why: `A ${first} le salió un 7: dejó ${robber.the} en tu ${terms.forest.one} y te robó. ${capitalize(knight.the)} lo mueve y roba, sin que nadie descarte.`,
        task: wide =>
          `${wide ? `En «${hand.development.title}»,` : `Toca ${cards} y`} juega tu ${knight.one}. Se puede antes de tirar.`,
      },
      // R-DEV-3, R-ROB-2, R-ROB-3
      chase: {
        why: `Bien. Solo puedes jugar ${development.a} por turno.`,
        task: `Mueve ${robber.the} a un terreno donde no tengas nada. Si hay rivales, robas.`,
        hint: 'Ahí bloquearías tu propio terreno. Elige uno sin construcciones tuyas.',
        meanwhile: `Pasan muchas rondas. Ahora tienes 3 ${city.many}: 6 puntos.`,
      },

      // R-LONG-1, R-LONG-4, R-WIN-1
      longest_road: {
        why: `La primera ruta de 5 ${road.many} seguidas gana la ${terms.longest_road.one}: 2 puntos. Si otra ruta la supera, cambia de manos.`,
        task: wide => `${shop(wide, road)} y alarga tu fila de 4 por una punta.`,
        hint: 'Esa no alarga la fila: las ramas no cuentan. Ponla en una de las dos puntas.',
      },
      // R-ARMY-1, R-ARMY-2, R-WIN-1
      largest_army: {
        why: `Tienes 8 puntos. ${capitalize(terms.largest_army.the)} da otros 2: es de quien juegue antes 3 ${knight.many}, hasta que alguien juegue más.`,
        task: wide =>
          `Ya jugaste 2. ${wide ? `En «${hand.development.title}», juega el tercero` : `Toca ${cards} y juega el tercero`}.`,
      },
      // R-WIN-2, R-WIN-3
      end: {
        why: 'Llegaste a 10 puntos en tu turno y la partida terminó en ese momento.',
        task: 'Ya puedes jugar una partida de verdad.',
      },
    } satisfies Record<string, StepText>,

    over: {
      title: '¡Ganaste! Ya sabes jugar',
      text: `Llegaste a 10 puntos en tu turno y la partida terminó en ese momento, sin mover ${robber.the}.`,
      remember: 'Para tu primera partida',
      /** R-TURN-1, R-TURN-4 · R-COMP-4 · R-SEVEN-1 · R-WIN-5 */
      tips: [
        'Cada turno: tira los dados, comercia y construye, y termina.',
        'Empieza junto a los números con más puntitos y a terrenos distintos.',
        'No guardes más de 7 cartas si puedes gastarlas.',
        'Si llegas a 10 en un turno ajeno, ganas al empezar el tuyo, si aún los tienes.',
      ],
    },
  }
}
