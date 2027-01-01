import { capitalize, count, listAnd, listOr, number, plural } from '../format'
import type { CardCode, ResourceCode, Terms } from '../terms'
import { resourceList } from './game'

type Amounts = Partial<Record<CardCode, number>>
type Terrain = 'forest' | 'hills' | 'pasture' | 'fields' | 'mountains'
type Playable = 'knight' | 'road_building' | 'year_of_plenty' | 'monopoly'
type Award = 'longest_road' | 'largest_army'

/** A player in a sentence. `me`: the sentence speaks to the reader. */
export interface Who {
  name: string
  me: boolean
}

const points = (value: number) => count(value, { one: 'punto', other: 'puntos' })
const cards = (value: number) => count(value, { one: 'carta', other: 'cartas' })

/** "Tiraste" or "Ana tiró" */
export const did = (who: Who, mine: string, theirs: string) =>
  who.me ? mine : `${who.name} ${theirs}`
/** "a ti", "a Ana" */
const to = (who: Who) => (who.me ? 'a ti' : `a ${who.name}`)
const withWho = (who: Who) => (who.me ? 'contigo' : `con ${who.name}`)
/** "Ana, Bruno y tú": the reader comes last. */
const everyone = (people: Who[]) =>
  listAnd([
    ...people.filter(({ me }) => !me).map(({ name }) => name),
    ...(people.some(({ me }) => me) ? ['tú'] : []),
  ])
const isEmpty = (amounts: Amounts) => Object.values(amounts).every(value => !value)

/** Players, turn, clocks, log and reactions: what is going on in the game. */
export const status = (terms: Terms) => {
  const amounts = (value: Amounts) => resourceList(terms, value)
  const received = (who: Who, value: Amounts) =>
    `${did(who, 'Recibiste', 'recibió')} ${amounts(value)}.`

  return {
    player: {
      list: 'Jugadores',
      unnamed: 'Jugador',
      bot: 'Bot',
      colour: {
        blue: 'azul',
        red: 'rojo',
        orange: 'naranja',
        white: 'blanco',
        green: 'verde',
        brown: 'marrón',
      },
      /** Two players with the same name. */
      withColour: (name: string, colour: string) => `${name} (${colour})`,
      you: 'Tú',
      guest: 'Sin cuenta',
      details: (name: string) => `Ver detalles de ${name}`,
      points,
      hiddenPoints: (value: number) => `y ${points(value)} que solo ves tú`,
      handCards: (value: number) => `${cards(value)} en la mano`,
      development: (value: number) => terms.development.count(value),
      knights: (value: number) =>
        `${terms.knight.count(value)} ${plural(value, { one: 'jugado', other: 'jugados' })}`,
      routeLength: (value: number) => `Ruta de ${number(value)}`,
      onTurn: 'Juega',
      pending: 'Pendiente',
      winner: 'Ganó',
      offline: 'Sin conexión',
      botIn: (time: string) => `Bot en ${time}`,
      botInLabel: (time: string) => `Sin conexión. Un bot jugará en ${time}.`,
      botPlays: 'Juega un bot',
    },

    details: {
      colour: 'Color',
      points: 'Puntos a la vista',
      finalPoints: 'Puntos',
      ownPoints: 'Tus puntos en total',
      handCards: 'Cartas en la mano',
      development: `${terms.development.titleMany} sin jugar`,
      knights: `${terms.knight.titleMany} jugados`,
      longestRoute: 'Ruta más larga',
      left: 'Piezas que quedan',
      /** `city` is null in a game that has none. */
      pieces: (road: number, settlement: number, city: number | null) =>
        listAnd([
          terms.road.count(road),
          terms.settlement.count(settlement),
          ...(city === null ? [] : [terms.city.count(city)]),
        ]),
      awards: 'Premios',
      control: 'Quién juega',
      person: 'La persona',
      guest: 'Una persona sin cuenta',
      grace: 'Se desconectó. Si no vuelve a tiempo, jugará un bot.',
      bot: {
        disconnected: 'Un bot, porque la persona se desconectó',
        idle: 'Un bot, porque la persona no respondió a tiempo',
        left: 'Un bot, porque la persona dejó la partida',
        easy: 'Un bot fácil',
        medium: 'Un bot de nivel medio',
        hard: 'Un bot difícil',
      },
    },

    turn: {
      label: 'Turno',
      number: (value: number) => `Turno ${number(value)}`,
      roll: 'Tirar los dados',
      end: 'Terminar turno',
      resume: 'Volver a jugar',
      botPlaysForYou: 'Un bot juega por ti.',
      youLeft: 'Dejaste la partida. Un bot juega por ti.',
      stopped: 'La partida se detuvo. Nadie ganó.',
      /** What the reader must do now. */
      mine: {
        first_player: 'Tira los dados. Empieza quien saque más.',
        setup_settlement: (round: 1 | 2) =>
          `Coloca tu ${round === 1 ? 'primer' : 'segundo'} ${terms.settlement.one}.`,
        setup_road: `Coloca ${terms.road.a} junto a ese ${terms.settlement.one}.`,
        roll: 'Tira los dados.',
        rollOrPlay: `Tira los dados o juega ${terms.development.a}.`,
        discard: (value: number) => `Salió un 7. Descarta ${cards(value)}.`,
        move_robber: `Mueve ${terms.robber.the} a otro terreno.`,
        steal: (targets: string[]) => `Elige a quién robarle: ${listOr(targets)}.`,
        main: 'Construye, comercia o termina tu turno.',
        partner: 'Juegas como pareja: construye, comercia con el banco o termina.',
        road_building: {
          2: `Coloca ${terms.road.a} gratis.`,
          1: `Coloca otra ${terms.road.one} gratis.`,
        },
        /** Where each may be a road or a piece of the expansion. */
        free_pieces: { 2: 'Coloca una pieza gratis.', 1: 'Coloca otra pieza gratis.' },
        finished: '¡Ganaste la partida!',
      },
      /** While the reader waits. */
      theirs: {
        first_player: (people: string[]) =>
          `Falta que ${plural(people.length, { one: 'tire', other: 'tiren' })} ${listAnd(people)}.`,
        setup_settlement: (name: string, round: 1 | 2) =>
          `${name} coloca su ${round === 1 ? 'primer' : 'segundo'} ${terms.settlement.one}.`,
        setup_road: (name: string) => `${name} coloca ${terms.road.a}.`,
        roll: (name: string) => `${name} va a tirar los dados.`,
        discard: (people: string[]) =>
          `Falta que ${plural(people.length, { one: 'descarte', other: 'descarten' })} ${listAnd(people)}.`,
        move_robber: (name: string) => `${name} mueve ${terms.robber.the}.`,
        steal: (name: string) => `${name} elige a quién robarle.`,
        main: (name: string) => `Es el turno de ${name}.`,
        partner: (name: string) => `${name} juega como pareja.`,
        offer: (name: string) => `${name} te ofrece un trato. ¿Aceptas?`,
        request: (name: string) => `${name} busca un trato. Puedes proponerle uno.`,
        road_building: (name: string) => `${name} coloca ${terms.road.many} gratis.`,
        free_pieces: (name: string) => `${name} coloca piezas gratis.`,
        finished: (name: string) => `${name} ganó la partida.`,
      },
    },

    /** What just happened to the reader, over the hand and in an open sheet. */
    ownNews: {
      turnOver: 'Se acabó tu tiempo y terminó tu turno.',
      byTimer: (what: string) => `Se acabó tu tiempo. ${what}`,
    },

    clock: {
      label: (who: Who, time: string) =>
        who.me ? `Tu tiempo: ${time}` : `Tiempo de ${who.name}: ${time}`,
      pausedLabel: (who: Who, time: string) =>
        `${who.me ? 'Tu reloj' : `El reloj de ${who.name}`} está en pausa con ${time}`,
      /** "1:05" on screen, "1 minuto y 5 segundos" for a screen reader. */
      spoken: (seconds: number) => {
        const minutes = Math.floor(seconds / 60)
        const rest = seconds % 60
        const parts = [
          ...(minutes ? [count(minutes, { one: 'minuto', other: 'minutos' })] : []),
          ...(rest || !minutes ? [count(rest, { one: 'segundo', other: 'segundos' })] : []),
        ]
        return listAnd(parts)
      },
    },

    log: {
      title: 'Qué pasó',
      empty: 'Todavía no pasó nada.',
      latest: 'Ir a lo más reciente',
      byTimer: 'Se acabó el tiempo',
      byBot: 'Jugó un bot',
    },

    /** One sentence for each event of the engine. `eventSentence` picks the right one. */
    event: {
      first_player_rolled: (who: Who, [a, b]: readonly [number, number]) =>
        `${did(who, 'Sacaste', 'sacó')} ${a + b} (${a} y ${b}) para ver quién empieza.`,
      first_player_tied: (people: Who[]) => `Empate entre ${everyone(people)}: tiran otra vez.`,
      first_player_chosen: (who: Who) => `${did(who, 'Empiezas', 'empieza')} la partida.`,
      turn_started: (who: Who, turn: number) =>
        `Turno ${number(turn)}: ${who.me ? 'te toca a ti' : who.name}.`,
      dice_rolled: (who: Who, [a, b]: readonly [number, number]) =>
        `${did(who, 'Sacaste', 'sacó')} ${a + b} (${a} y ${b}).`,
      received,
      nothing_produced: 'Nadie recibió cartas.',
      shortage: (resource: CardCode, supply: number, receiver: Who | null) => {
        const word = terms[resource].one
        if (supply === 0) return `${capitalize(terms.supply.the)} no tenía ${word}.`
        const had = `${capitalize(terms.supply.the)} solo tenía ${number(supply)} de ${word}`
        return receiver
          ? `${had}, todo para ${receiver.me ? 'ti' : receiver.name}.`
          : `${had} y no alcanzaba: nadie recibió ${word}.`
      },
      starting_resources: (who: Who, value: Amounts) =>
        isEmpty(value)
          ? `${did(who, 'Empiezas', 'empieza')} sin cartas.`
          : `${did(who, 'Empiezas', 'empieza')} con ${amounts(value)}.`,
      cards_discarded: (who: Who, value: Amounts) =>
        `${did(who, 'Descartaste', 'descartó')} ${amounts(value)}.`,
      /** `place`: null when the board is not at hand. */
      robber_moved: (
        who: Who,
        place: {
          terrain: Terrain | 'desert' | 'fair'
          disc: number | null
          /** Of a fair, where there are several. */
          letter?: string | null
        } | null
      ) => {
        const moved = `${did(who, 'Moviste', 'movió')} ${terms.robber.the}`
        if (!place) return `${moved}.`
        const word = terms[place.terrain]
        return place.disc === null
          ? `${moved} ${word.toThe}${place.letter ? ` ${place.letter}` : ''}.`
          : `${moved} a ${word.a} (${number(place.disc)}).`
      },
      theft_empty: (thief: Who, victim: Who) =>
        victim.me
          ? `${thief.name} no pudo robarte: no tenías cartas.`
          : `${did(thief, 'No pudiste', 'no pudo')} robarle ${to(victim)}: no tenía cartas.`,
      theft_hidden: (thief: Who, victim: Who) =>
        victim.me
          ? `${thief.name} te robó una carta.`
          : `${thief.me ? 'Le robaste' : `${thief.name} le robó`} una carta ${to(victim)}.`,
      theft_seen: (thief: Who, victim: Who, resource: CardCode) =>
        victim.me
          ? `${thief.name} te robó 1 de ${terms[resource].one}.`
          : `${thief.me ? 'Le robaste' : `${thief.name} le robó`} 1 de ${terms[resource].one} ${to(victim)}.`,
      road_built: {
        setup: (who: Who) => `${did(who, 'Colocaste', 'colocó')} ${terms.road.a}.`,
        purchase: (who: Who) => `${did(who, 'Construiste', 'construyó')} ${terms.road.a}.`,
        road_building: (who: Who) => `${did(who, 'Colocaste', 'colocó')} ${terms.road.a} gratis.`,
      },
      settlement_built: {
        setup: (who: Who) => `${did(who, 'Colocaste', 'colocó')} ${terms.settlement.a}.`,
        purchase: (who: Who) => `${did(who, 'Construiste', 'construyó')} ${terms.settlement.a}.`,
      },
      city_built: (who: Who) => `${did(who, 'Construiste', 'construyó')} ${terms.city.a}.`,
      development_bought_hidden: (who: Who) =>
        `${did(who, 'Compraste', 'compró')} ${terms.development.a}.`,
      development_bought_seen: (who: Who, card: Playable | 'victory_point') =>
        `${did(who, 'Compraste', 'compró')} ${terms.development.a}: ${terms[card].title}.`,
      development_played: (who: Who, card: Playable) =>
        `${did(who, 'Jugaste', 'jugó')} la carta ${terms[card].title}.`,
      year_of_plenty_taken: (who: Who, value: Amounts) =>
        isEmpty(value)
          ? `${capitalize(terms.supply.the)} no tenía cartas: ${did(who, 'no recibiste', 'no recibió')} nada.`
          : `${did(who, 'Tomaste', 'tomó')} ${amounts(value)} de ${terms.supply.the}.`,
      monopoly_taken: (who: Who, resource: ResourceCode, losses: { who: Who; count: number }[]) => {
        const word = terms[resource]
        if (losses.length === 0)
          return `${did(who, 'Pediste', 'pidió')} ${word.the}, pero nadie tenía.`
        const parts = losses.map(({ who: loser, count: lost }) =>
          loser.me
            ? count(lost, { one: 'carta tuya', other: 'cartas tuyas' })
            : `${number(lost)} de ${loser.name}`
        )
        return `${did(who, 'Te quedaste', 'se quedó')} con ${word.agree('tod')} ${word.the}: ${listAnd(parts)}.`
      },
      supply_traded: (who: Who, give: CardCode, rate: number, get: CardCode, got = 1) =>
        `${did(who, 'Cambiaste', 'cambió')} ${amounts({ [give]: rate })} por ${amounts({ [get]: got })} con ${terms.supply.the}.`,
      offer_made: (who: Who, give: Amounts, get: Amounts) => {
        if (isEmpty(give))
          return `${did(who, 'Pediste', 'pidió')} ${amounts(get)} y ${who.me ? 'esperas' : 'espera'} propuestas.`
        if (isEmpty(get))
          return `${did(who, 'Ofreciste', 'ofreció')} ${amounts(give)} y ${who.me ? 'esperas' : 'espera'} propuestas.`
        return `${did(who, 'Ofreciste', 'ofreció')} ${amounts(give)} por ${amounts(get)}.`
      },
      offer_cancelled: (who: Who) => `${did(who, 'Retiraste tu', 'retiró su')} oferta.`,
      offer_accepted: (who: Who) => `${did(who, 'Aceptaste', 'aceptó')} la oferta.`,
      offer_declined: (who: Who) => `${did(who, 'Rechazaste', 'rechazó')} la oferta.`,
      proposal_made: (who: Who, give: Amounts, get: Amounts) =>
        `${did(who, 'Propusiste', 'propuso')} dar ${amounts(give)} por ${amounts(get)}.`,
      proposal_withdrawn: (who: Who) => `${did(who, 'Retiraste tu', 'retiró su')} propuesta.`,
      trade_completed: (who: Who, partner: Who, give: Amounts, get: Amounts) =>
        `${did(who, 'Cambiaste', 'cambió')} ${amounts(give)} por ${amounts(get)} ${withWho(partner)}.`,
      award_changed: (award: Award, previous: Who | null, holder: Who | null) => {
        const word = terms[award]
        const owner = (who: Who) => (who.me ? word.agree('tuy') : `de ${who.name}`)
        const before = previous ? ` Antes era ${owner(previous)}.` : ''
        return holder
          ? `${capitalize(word.the)} ahora es ${owner(holder)}: ${points(2)}.${before}`
          : `Ahora nadie tiene ${word.the}.${before}`
      },
      game_finished: (who: Who, total: number) =>
        `${did(who, 'Ganaste', 'ganó')} la partida con ${points(total)}.`,
    },

    reaction: {
      open: 'Enviar un gesto o una frase',
      emotes: 'Gestos',
      phrases: 'Frases',
      wait: 'Espera un momento para enviar otro.',
      phrase: {
        hello: '¡Hola!',
        good_luck: '¡Suerte!',
        thanks: 'Gracias',
        sorry: 'Perdón',
        nice_move: 'Buena jugada',
        one_moment: 'Un momento',
        your_turn: 'Te toca',
        deal: 'Trato hecho',
        no_deal: 'No me conviene',
        good_game: 'Buena partida',
      },
      emote: {
        laugh: 'Risa',
        cry: 'Llanto',
        angry: 'Enojo',
        surprised: 'Sorpresa',
        applause: 'Aplauso',
        thinking: 'Duda',
      },
      says: (name: string, text: string) => `${name}: ${text}`,
    },

    /** The developer page of the panels, /dev/paneles. */
    dev: {
      title: 'Paneles de la partida',
      intro: 'Página para desarrollo. Los datos son de muestra y nada se envía.',
      phase: 'Fase',
      role: 'Quién mira',
      extra: 'Caso',
      sent: 'Último envío',
      nothing: 'Nada',
      theme: 'Tema',
      picker: 'Selector de cartas',
      pick: 'Elige 4 cartas',
      add: 'Agregar suceso',
    },
  }
}
