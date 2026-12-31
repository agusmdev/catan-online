import { capitalize, count, listAnd, listOr, number, plural } from '../format'
import type { CardCode, Terms } from '../terms'
import { resourceList } from './game'
import { did, type Who } from './status'

type Quarter = 'works' | 'fair' | 'watch'
type Good = 'tile' | 'ale' | 'steel'
type Edict =
  | 'road_crew'
  | 'masons'
  | 'good_seam'
  | 'full_kilns'
  | 'market_day'
  | 'toll'
  | 'town_feast'
  | 'caravan'
  | 'alarm_bell'
  | 'levy'
  | 'ambush'
  | 'scouts'
type Amounts = Partial<Record<CardCode, number>>
/** The numbers that the texts say. They come from the folder of the expansion. */
interface Rules {
  pointsToWin: number
  thrivingPoints: number
  landmarkPoints: number
  laurelPoints: number
  quarterCost: readonly number[]
  ruinPoints: number
  landmarkCost: number
  landmarkSplendour: number
  edictCost: number
  edictWithoutQuarter: number
  freeMarches: number
  ambush: number
  scoutDays: number
  banners: number
  marchSteps: number
  campaigns: number
  attackDay: number
  firstStrength: number
  strengthStep: number
  topStrength: number
  topRank: number
  roundDays: { few: number; many: number }
  manyPlayers: number
  wallDefence: number
  watchDefence: number
}
interface CityWords {
  colour: string
  place: string
  isRuin: boolean
  hasWall: boolean
  quarters: Quarter[]
  landmark: Quarter | null
  isNamed: boolean
}

/** What the reader can do about the siege: features/expansions/murallas/advice.ts. */
interface Way {
  type: 'wall' | 'watch' | 'banner' | 'recruit' | 'banners' | 'ambush'
  value: number
}

const days = (value: number) => count(value, { one: 'jornada', other: 'jornadas' })
const points = (value: number) => count(value, { one: 'punto', other: 'puntos' })

/**
 * The expansion Murallas y Estandartes: contracts/murallas.md. Not part of `t`, so that only its
 * games and rooms download it: see `later` in ../es.ts.
 */
export const wallsGame = (terms: Terms, rules: Rules) => {
  const { edict, banner, city, good, landmark, raid, road, ruin, supply, wall } = terms
  /** What a laurel is worth, wherever one is won or in reach. */
  const prize = `+${points(rules.laurelPoints)}`
  const quarters: Record<Quarter, string> = { works: 'Obra', fair: 'Feria', watch: 'Guardia' }
  const landmarks: Record<Quarter, string> = {
    works: 'Torre del Reloj',
    fair: 'Lonja Mayor',
    watch: 'Ciudadela',
  }
  const edicts: Record<Edict, string> = {
    road_crew: `Cuadrilla de ${terms.edge.many}`,
    masons: 'Maestros canteros',
    good_seam: 'Buena veta',
    full_kilns: 'Hornos llenos',
    market_day: `Día de ${terms.fair.one}`,
    toll: 'Portazgo',
    town_feast: 'Fiesta mayor',
    caravan: 'Caravana',
    alarm_bell: 'Toque de rebato',
    levy: 'Leva',
    ambush: 'Emboscada',
    scouts: 'Exploradores',
  }
  const rankName = (rank: number) => ['', 'patrulla', 'compañía', 'hueste'][rank] ?? ''
  /** "tu ciudad" or "la ciudad de Ana" */
  const cityOf = (who: Who) => (who.me ? `tu ${city.one}` : `la ${city.one} de ${who.name}`)
  /** "de Ana" or "tuyo" */
  const of = (who: Who) => (who.me ? 'tuyo' : `de ${who.name}`)
  /** "2 laureles (6 puntos)" */
  const laurels = (value: number) =>
    `${count(value, { one: 'laurel', other: 'laureles' })}${value ? ` (${points(value * rules.laurelPoints)})` : ''}`
  const raidName = capitalize(raid.the)
  /** Each way to help a city, as an order and as a name. */
  const wayNames: Record<Way['type'], { order: string; name: string }> = {
    wall: { order: `levanta ${wall.a}`, name: wall.one },
    watch: { order: `abre ${quarters.watch}`, name: quarters.watch },
    banner: { order: `lleva ${banner.a}`, name: banner.one },
    recruit: { order: `recluta ${banner.a}`, name: banner.one },
    banners: { order: `lleva ${banner.many}`, name: banner.many },
    ambush: { order: `proclama ${edicts.ambush}`, name: edicts.ambush },
  }
  const wayValue = ({ type, value }: Way) =>
    `(${type === 'banners' ? 'hasta ' : ''}${type === 'ambush' ? '−' : '+'}${number(value)})`
  const waysList = (ways: Way[], isAll: boolean, form: 'order' | 'name') =>
    (isAll ? listAnd : listOr)(ways.map(way => `${wayNames[way.type][form]} ${wayValue(way)}`))
  const ranks = (value: number) => count(value, { one: 'rango', other: 'rangos' })
  const missing = (value: number) =>
    `${plural(value, { one: 'Falta', other: 'Faltan' })} ${number(value)}`
  const defence = (value: number) => `${number(value)} de defensa`

  return {
    summary: `gana quien llega a ${points(rules.pointsToWin)}`,
    quarters,
    landmarks,
    edicts,
    rank: rankName,
    /** Where a city is: "Cerro 8, bosque 9 y montaña 3". */
    ground: (hexes: string[]) => capitalize(listAnd(hexes)),
    /** What the ports do not explain: the rate that the quarter gives. */
    rate: `Tu ${quarters.fair}`,

    /** What each edict does (contracts/murallas.md section 8). */
    effect: {
      road_crew: `En este turno, cada ${road.one} te cuesta solo 1 de ${terms.wood.one}.`,
      masons: 'El próximo barrio que abras en este turno no cuesta nada.',
      good_seam: `Elige un terreno con número y un edificio tuyo, sin ${terms.robber.one}. Tomas lo que producen ahí tus edificios.`,
      full_kilns: 'Tus talleres que ya trabajaron en este turno pueden trabajar otra vez.',
      market_day: `Tu próximo cambio con ${supply.the} en este turno te da 2 cartas en vez de 1.`,
      toll: `Cada rival con un edificio en un terreno con ${banner.a} tuyo te da 1 carta al azar.`,
      town_feast: `Toma 2 ${good.many} a tu elección. Después, cada rival con ${city.a} en pie toma 1 de ${terms.ale.one}.`,
      caravan: `Toma 1 ${terms.resource.one} por cada tipo de terreno que tocan tus ${city.many} en pie.`,
      alarm_bell: `Tus próximas ${number(rules.freeMarches)} marchas en este turno son gratis.`,
      levy: `Recluta gratis ${banner.a} en un terreno con un edificio tuyo.`,
      ambush: `El ataque de esta campaña tiene ${number(rules.ambush)} menos de fuerza.`,
      scouts: `Mueve a ${raid.the} 1 o ${number(rules.scoutDays)} jornadas, hacia atrás o hacia adelante.`,
    } satisfies Record<Edict, string>,

    /** The army and the city that it goes for: beside the board, and in the strip of a phone. */
    siege: {
      title: raid.title,
      campaign: (value: number) => `Campaña ${number(value)} de ${number(rules.campaigns)}`,
      campaignShort: (value: number) => `Campaña ${number(value)}/${number(rules.campaigns)}`,
      day: (value: number) => `Jornada ${number(value)} de ${number(rules.attackDay)}`,
      brief: (campaign: number, day: number) =>
        `Camp. ${number(campaign)}/${number(rules.campaigns)} · Jornada ${number(day)}/${number(rules.attackDay)}`,
      /** What another round or a 7 does. A round is `perRound` days, and a 7 is one. */
      next: (left: number, hasTarget: boolean, perRound: number) => {
        const comes = hasTarget ? 'ataca' : 'pasa de largo'
        if (left <= 1) return `Con otra ronda o un 7, ${comes}.`
        if (left <= perRound) return `Con otra ronda, ${comes}. Con un 7, avanza 1.`
        const pace =
          perRound === 1 ? '1 por ronda o 7' : `${number(perRound)} por ronda y 1 por cada 7`
        return `${hasTarget ? 'Ataca en' : 'Quedan'} ${days(left)}: ${pace}.`
      },
      nextShort: (left: number, hasTarget: boolean, perRound: number) => {
        const comes = hasTarget ? 'ataca' : 'pasa'
        if (left <= 1) return `Ronda o 7: ${comes}`
        if (left <= perRound) return `Ronda: ${comes}`
        return perRound === 1 ? 'Ronda o 7: +1' : `Ronda: +${number(perRound)} · 7: +1`
      },
      goesFor: (who: Who) => `Va por ${cityOf(who)}`,
      last: 'Último ataque',
      /** On a phone, for some seconds after it. A long name is cut at its end, and never the numbers. */
      resultShort: (who: Who, held: boolean, strength: number, value: number) =>
        `${held ? 'Resistió' : 'Cayó'} (${number(strength)} contra ${number(value)}) ${cityOf(who)}`,
      result: (who: Who, held: boolean, strength: number, value: number) =>
        `${held ? 'Resistió' : 'Cayó'} ${cityOf(who)}: ${number(strength)} contra ${number(value)}`,
      nobody: `Esta vez no va por nadie. Después señalará la ${city.one} con más esplendor.`,
      nobodyShort: `Sin ${city.one} señalada`,
      home: `${raidName} se fue a casa.`,
      homeGoal: (value: number) => `Ahora gana quien tenga ${points(value)} en su turno.`,
      goal: (value: number) => `Se gana con ${points(value)}`,
      strength: 'Fuerza',
      defence: 'Defensa',
      versus: (strength: number, value: number) =>
        `Fuerza ${number(strength)} contra defensa ${number(value)}.`,
      holds: 'Resiste',
      falls: 'Cae',
      laurel: (who: Who) => `Hoy resiste, y el laurel sería ${of(who)}: ${prize}.`,
      sacked: (value: number) => `Hoy cae y queda en ruinas. ${missing(value)} de defensa.`,
      /** Beside the board, in one line. */
      holdsShort: (who: Who) =>
        `Resiste · laurel (+${number(rules.laurelPoints)}) para ${who.me ? 'ti' : who.name}`,
      fallsShort: (value: number) => `Cae · ${missing(value).toLowerCase()} de defensa`,
      /** What the reader can do about it. The panel says beside it how much is missing. */
      advice: {
        /** "Levanta una muralla (+3) o recluta un estandarte (+1)." */
        save: (ways: Way[], isAll: boolean, wins: boolean) =>
          `${capitalize(waysList(ways, isAll, 'order'))}${wins ? ` y ganas el laurel: ${prize}` : ''}.`,
        /** `most`: what the reader can add now, in their last turn before the attack. */
        ask_help: (most?: number) => {
          if (most === undefined) return 'Busca quien te ayude.'
          return most > 0
            ? `Ahora puedes sumar ${number(most)}: busca quien te ayude.`
            : 'Con tus cartas no sumas nada: busca quien te ayude.'
        },
        keep_laurel: (value: number, ways: Way[], isAll: boolean) =>
          `Suma ${number(value)} y el laurel es tuyo (${prize}): ${waysList(ways, isAll, 'order')}.`,
        take_laurel: (value: number, hasSome: boolean) =>
          `Si llevas ${ranks(value)}${hasSome ? ' más' : ''}, el laurel es tuyo: ${prize}.`,
        too_far: (value: number, most: number) =>
          `Para el laurel (${prize}) te faltan ${ranks(value)}, y puedes llevar ${number(most)}.`,
        no_need: (owner: Who) => `${owner.name} no necesita ayuda: ahí no ganas el laurel.`,
      },
      /** The same in the strip of a small phone, which has room for five words. */
      adviceShort: {
        save: (value: number, ways: Way[], isAll: boolean) =>
          `${missing(value)}: ${
            isAll
              ? listAnd(ways.map(({ type }) => wayNames[type].name))
              : waysList(ways.slice(0, 1), true, 'name')
          }`,
        ask_help: (value: number) => `${missing(value)}: pide ayuda`,
        keep_laurel: (value: number) =>
          `Con ${number(value)} más, laurel (+${number(rules.laurelPoints)})`,
        take_laurel: (value: number, hasSome: boolean) =>
          `Con ${ranks(value)}${hasSome ? ' más' : ''}, laurel (+${number(rules.laurelPoints)})`,
      },
      missing: (value: number) => `${missing(value)}.`,
      /** Where the defence comes from. */
      from: 'Qué la defiende',
      fromNothing: 'Nada la defiende todavía.',
      wall: wall.title,
      watch: quarters.watch,
      banners: (who: Who) => (who.me ? `Tus ${banner.many}` : `${banner.titleMany} de ${who.name}`),
      strengthNote: `Su fuerza empieza en ${number(rules.firstStrength)} y sube ${number(rules.strengthStep)} con cada ataque, hasta ${number(rules.topStrength)}.`,
      ambushed: `Le espera una emboscada: ${number(rules.ambush)} menos de fuerza.`,
      ground: `La ${city.one} está marcada con un cuervo, y su terreno con una línea roja. Ahí defienden los ${banner.many} de cualquiera.`,
    },

    /** What a move meant for the reader: the line over the hand says it for some seconds. */
    news: {
      attack: ({
        owner,
        laurel,
        held,
        strength,
        defence: value,
      }: {
        owner: Who
        laurel: Who | null
        held: boolean
        strength: number
        defence: number
      }) => {
        const sum = `fuerza ${number(strength)} contra defensa ${number(value)}`
        if (!held) {
          const ruined = owner.me ? ' Queda en ruinas hasta que la repares.' : ''
          return `Cayó ${cityOf(owner)}: ${sum}.${ruined}`
        }
        if (!laurel) return `Resistió ${cityOf(owner)}: ${sum}.`
        const isOwn = laurel.me === owner.me && laurel.name === owner.name
        const saved = isOwn ? '' : did(laurel, 'La salvaste tú y ', 'la salvó y ')
        const wins = `${laurel.me ? 'ganas' : 'gana'} el laurel: ${prize}.`
        const who = isOwn && !laurel.me ? `${laurel.name} ` : ''
        return `Resistió ${cityOf(owner)}: ${sum}. ${capitalize(`${who}${saved}${wins}`)}`
      },
      named: `Ahora ${raid.the} va por tu ${city.one}.`,
      bannerHome: `Tu ${banner.one} vuelve a tu ${supply.one}.`,
      ended: (value: number) =>
        `${raidName} se fue a casa. Ahora gana quien tenga ${points(value)} en su turno.`,
      scouts: (who: Who, day: number) =>
        `${who.name} proclamó ${edicts.scouts}: ${raid.the} pasa a la jornada ${number(day)}.`,
      ambush: (who: Who, value: number) =>
        `${who.name} proclamó ${edicts.ambush}: el ataque tendrá ${number(value)} menos de fuerza.`,
      gift: (who: Who, card: Edict, taken: Amounts) =>
        `${who.name} proclamó ${edicts[card]}: recibes ${resourceList(terms, taken)}.`,
    },

    /** What an edict left for the rest of the turn. */
    now: {
      title: 'En este turno',
      road_crew: `${road.titleMany} por 1 de ${terms.wood.one}`,
      masons: 'El próximo barrio es gratis',
      market_day: `El próximo cambio con ${supply.the} da 2 cartas`,
      marches: (value: number) => `${count(value, { one: 'marcha', other: 'marchas' })} gratis`,
    },

    /** The own cities, with everything that is done in one. */
    cities: {
      title: `Tus ${city.many}`,
      button: city.titleMany,
      empty: `Todavía no tienes ${city.many}. Convierte ${terms.settlement.a} en ${city.one}: su taller hace ${good.many}, y con ellas abres barrios.`,
      waits: 'Se hace en tu turno, después de tirar los dados.',
      watching: 'Aquí ven sus talleres y barrios quienes juegan.',
      splendour: (value: number) => `Esplendor ${number(value)}`,
      thriving: `Próspera: +${points(rules.thrivingPoints)}`,
      named: `${raidName} va por esta ${city.one}`,
      ruined: `En ruinas: sin taller, y con los barrios cerrados.`,
      workshop: 'Taller',
      worked: 'Ya trabajó en este turno',
      ready: 'Puede trabajar una vez en cada turno',
      noGoods: `Su terreno no sirve para hacer ${good.many}`,
      make: (which: Good) => `Hacer ${terms[which].one}`,
      quartersTitle: 'Barrios',
      isOpen: 'Abierto',
      isClosed: 'Cerrado',
      open: (which: Quarter) => `Abrir ${quarters[which]}`,
      free: 'Gratis',
      landmark: (which: Quarter) => `Construir ${landmarks[which]}`,
      landmarkNote: `+${points(rules.landmarkPoints)}`,
      hasLandmark: (which: Quarter) => `${landmarks[which]}: +${points(rules.landmarkPoints)}`,
      wall: `Levantar ${wall.one}`,
      wallNote: `+${defence(rules.wallDefence)}`,
      hasWall: `Con ${wall.one}`,
      repair: `Reparar la ${city.one}`,
      cost: (cost: Amounts) => {
        const list = resourceList(terms, cost)
        return list ? `Cuesta ${list}.` : 'Gratis.'
      },
      missing: (cost: Amounts) => `Te falta ${resourceList(terms, cost)}.`,
      gives: 'Qué da cada barrio',
      ability: {
        works: `Su taller no gasta ${terms.wood.one}.`,
        fair: `Cambias con ${supply.the} 3 cartas iguales por 1, y 2 ${good.many} iguales por 1.`,
        watch: `+${defence(rules.watchDefence)}, y tus ${banner.many} nuevos en su terreno empiezan como ${rankName(2)}.`,
      } satisfies Record<Quarter, string>,
      prices: `Los barrios de una ${city.one} cuestan ${listAnd(rules.quarterCost.map(number))}, en el orden en que los abres. Con los tres, la ${city.one} es próspera.`,
    },

    /** The three open edicts. */
    board: {
      title: `Tablón de ${edict.many}`,
      about: `Los ven todos. En tu turno puedes proclamar uno. Sin su barrio en ${city.a} en pie cuesta ${good.count(rules.edictWithoutQuarter)} más.`,
      changes: 'Cambian después de cada campaña.',
      proclaim: 'Proclamar',
      proclaimNamed: (card: Edict) => `Proclamar ${edicts[card]}`,
      free: 'Gratis',
      /** Beside the price. */
      dearer: (which: Quarter) =>
        `sin ${quarters[which]}, ${number(rules.edictWithoutQuarter)} más`,
      canNow: 'Puedes proclamarlo ahora',
      gone: 'Ya proclamados',
      times: (card: Edict, value: number) =>
        `${edicts[card]}${value > 1 ? ` (${number(value)})` : ''}`,
      blocked: {
        waiting: 'Se proclama en tu turno, después de tirar los dados.',
        proclaimed: 'Ya proclamaste uno en este turno.',
        good: (which: Good, value: number) => `${missing(value)} de ${terms[which].one}.`,
        road_crew: `Ya vale en este turno, o no te quedan ${road.many}.`,
        masons: `Ya vale en este turno, o a tus ${city.many} no les falta ningún barrio.`,
        good_seam: 'Ningún terreno tuyo daría cartas ahora.',
        full_kilns: 'Ningún taller tuyo trabajó todavía en este turno.',
        market_day: 'Ya vale para tu próximo cambio.',
        toll: `Ningún rival con cartas tiene un edificio donde están tus ${banner.many}.`,
        town_feast: `No quedan ${good.many} en ${supply.the}.`,
        caravan: `${capitalize(supply.the)} no tiene lo que darían tus ${city.many}.`,
        alarm_bell: `No tienes ${banner.many} que puedan marchar.`,
        levy: `Tus ${number(rules.banners)} ${banner.many} ya están en juego, o no hay un terreno libre.`,
        ambush: 'Ya hay una emboscada en esta campaña, o nadie a quien atacar.',
        scouts: 'Ya salieron en esta campaña.',
      } satisfies Record<Edict | 'waiting' | 'proclaimed', string> & {
        good: (which: Good, value: number) => string
      },
      dialog: {
        title: (card: Edict) => `¿Proclamar ${edicts[card]}?`,
        cancel: 'Cancelar',
        feast: `Elige 2 ${good.many}`,
        way: `¿Hacia dónde va ${raid.the}?`,
        back: (value: number) => `Atrás ${days(value)}`,
        forward: (value: number) => `Adelante ${days(value)}`,
        reaches: (day: number) => `Queda en la jornada ${number(day)}`,
      },
    },

    /**
     * What goes on a hex: the row, the question, the button. A screen reader hears the button before
     * the name: "Reclutar estandarte nuevo".
     */
    piece: {
      own: (rank: number) => `Tu ${rankName(rank)}`,
      recruit: {
        name: `${banner.title} nuevo`,
        ask: `Elige dónde se forma tu ${banner.one}`,
        trial: `¿${capitalize(banner.a)} aquí?`,
        confirm: 'Reclutar',
        full: 'No hay un terreno libre junto a tus edificios.',
      },
      march: {
        name: `${banner.title} en marcha`,
        ask: `Elige qué ${banner.one} marcha`,
        askTo: `Elige a dónde marcha, a 1 o ${number(rules.marchSteps)} pasos`,
        trial: '¿Marchar hasta aquí?',
        confirm: 'Marchar',
        needs: 'No hay un terreno libre a su alcance.',
      },
      good_seam: {
        ask: 'Elige el terreno que produce',
        trial: '¿Producir aquí?',
        confirm: 'Proclamar',
      },
      levy: {
        ask: `Elige dónde se forma tu ${banner.one}`,
        trial: `¿${capitalize(banner.a)} aquí?`,
        confirm: 'Proclamar',
      },
    },

    /** The numbers of a player. */
    seat: {
      title: 'Jugadores',
      laurels,
      banners: (value: number) => `${banner.count(value)} en el tablero`,
      /** For the results: "1 laurel (3 puntos), 1 ciudad próspera y 1 ciudad en ruinas". */
      result: (had: { laurels: number; landmarks: number; thriving: number; ruins: number }) =>
        listAnd([
          ...(had.laurels ? [laurels(had.laurels)] : []),
          ...(had.landmarks ? [landmark.count(had.landmarks)] : []),
          ...(had.thriving
            ? [
                count(had.thriving, {
                  one: `${city.one} próspera`,
                  other: `${city.many} prósperas`,
                }),
              ]
            : []),
          ...(had.ruins ? [ruin.count(had.ruins)] : []),
        ]),
      thriving: (value: number) =>
        count(value, { one: `${city.one} próspera`, other: `${city.many} prósperas` }),
      cities: (value: number) => `Ver las ${city.many} (${number(value)})`,
      noCities: `Todavía no hay ${city.many}.`,
    },

    /** What the flat board shows, for who does not see it. `colour` is the word for a player. */
    table: {
      title: `${city.titleMany} y ${banner.many}`,
      banner: (colour: string, rank: number, place: string) =>
        `${banner.title} ${colour}, ${rankName(rank)} de rango ${number(rank)}: ${place}`,
      city: ({
        colour,
        place,
        isRuin,
        hasWall,
        quarters: open,
        landmark: own,
        isNamed,
      }: CityWords) => {
        const parts = [
          ...(isNamed ? [`señalada por ${raid.the}`] : []),
          ...(hasWall ? [`con ${wall.one}`] : []),
          ...(open.length > 0
            ? [`barrios${isRuin ? ' cerrados' : ''}: ${listAnd(open.map(one => quarters[one]))}`]
            : []),
          ...(own ? [`${isRuin ? `${landmark.one} cerrado: ` : ''}${landmarks[own]}`] : []),
        ]
        return `${isRuin ? ruin.title : city.title}, ${colour}${parts.map(part => `, ${part}`).join('')}: ${place}`
      },
    },

    event: {
      good_made: (who: Who, which: Good) =>
        `${did(who, 'Hiciste', 'hizo')} 1 de ${terms[which].one} en un taller.`,
      quarter_opened: (who: Who, which: Quarter) =>
        `${did(who, 'Abriste', 'abrió')} el barrio ${quarters[which]}.`,
      landmark_built: (who: Who, which: Quarter) =>
        `${did(who, 'Construiste', 'construyó')} ${landmark.a}: ${landmarks[which]}.`,
      wall_built: (who: Who) => `${did(who, 'Levantaste', 'levantó')} ${wall.a}.`,
      city_repaired: (who: Who) => `${did(who, 'Reparaste', 'reparó')} ${ruin.a}.`,
      banner_recruited: (who: Who, rank: number) =>
        `${did(who, 'Reclutaste', 'reclutó')} una ${rankName(rank)}.`,
      banner_marched: (who: Who) => `${capitalize(banner.a)} ${of(who)} marchó.`,
      banner_rose: (who: Who, rank: number) =>
        `${capitalize(banner.a)} ${of(who)} subió a ${rankName(rank)}.`,
      banner_lost: (who: Who) =>
        `${capitalize(banner.a)} ${of(who)} volvió a casa con la ${city.one} perdida.`,
      edict_proclaimed: (who: Who, card: Edict) =>
        `${did(who, 'Proclamaste', 'proclamó')} ${edict.the} ${edicts[card]}.`,
      edict_opened: (card: Edict) => `Nuevo ${edict.one} en el tablón: ${edicts[card]}.`,
      cards_taken: (who: Who, taken: Amounts) =>
        `${did(who, 'Tomaste', 'tomó')} ${resourceList(terms, taken) || 'cero cartas'} de ${supply.the}.`,
      raid_moved: (from: number, day: number) =>
        day >= rules.attackDay
          ? `${raidName} llega a la jornada ${number(day)}.`
          : `${raidName} ${day < from ? 'retrocede' : 'avanza'} a la jornada ${number(day)} de ${number(rules.attackDay)}.`,
      raid_attacked: (who: Who, strength: number, value: number, held: boolean) =>
        `${raidName} atacó ${cityOf(who)}: fuerza ${number(strength)} contra defensa ${number(value)}. ${held ? 'Resistió' : 'Cayó'}.`,
      laurel_won: (who: Who) =>
        `${did(who, 'Ganaste', 'ganó')} un laurel por la defensa: ${prize}.`,
      city_ruined: (who: Who) =>
        `${who.me ? `Tu ${city.one}` : `La ${city.one} de ${who.name}`} quedó en ruinas.`,
      campaign_started: (campaign: number, target: Who | null) =>
        `Empieza la campaña ${number(campaign)}. ${raidName} ${
          target === null ? `no señala ninguna ${city.one}` : `va por ${cityOf(target)}`
        }.`,
      raid_ended: (value: number) =>
        `${raidName} se fue a casa. Ahora gana quien tenga ${points(value)} en su turno.`,
    },

    /** The help, for the room and for the game. */
    help: {
      title: 'Cómo se juega',
      goal: (value: number) =>
        `Gana quien tenga ${points(value)} en su turno. Tras ${number(rules.campaigns)} campañas, quien vaya primero.`,
      ideas: {
        siege: {
          title: `La Mesnada ataca una ${city.one}`,
          text: `Señala la de más esplendor: 1 por barrio y ${number(rules.landmarkSplendour)} por ${landmark.one}. Avanza ${days(rules.roundDays.few)} por ronda (${number(rules.roundDays.many)} si juegan ${number(rules.manyPlayers)} o más) y 1 con cada 7. En la jornada ${number(rules.attackDay)} ataca.`,
        },
        defence: {
          title: 'Resiste si su defensa llega a la fuerza',
          text: `La fuerza es ${number(rules.firstStrength)} en el primer ataque y sube ${number(rules.strengthStep)} en cada uno, hasta ${number(rules.topStrength)}. Defienden la ${wall.one} (${number(rules.wallDefence)}), el barrio ${quarters.watch} (${number(rules.watchDefence)}) y el rango de cada ${banner.one} en su terreno, de quien sea.`,
        },
        laurel: {
          title: `Quien la salva gana un laurel: ${points(rules.laurelPoints)}`,
          text: `Es del dueño si le bastó con lo suyo. Si no, del rival que más rango puso ahí.`,
        },
        ruins: {
          title: 'Si cae, queda en ruinas',
          text: `Pierde la ${wall.one}, vale ${points(rules.ruinPoints)} y produce como ${terms.settlement.a}. Sus barrios y su ${landmark.one} se cierran hasta que la reparas.`,
        },
        banners: {
          title: `Los ${banner.many} defienden y vigilan`,
          text: `Recluta uno en un terreno con un edificio tuyo. Por 1 de ${terms.wheat.one} marcha 1 o ${number(rules.marchSteps)} terrenos. ${capitalize(terms.robber.the)} no entra donde hay uno. Suben de rango, hasta ${number(rules.topRank)}, si la ${city.one} resiste.`,
        },
        workshops: {
          title: `Cada ${city.one} hace ${good.many}`,
          text: `Una por turno, con 1 de ${terms.wood.one} y 1 carta de su terreno: ${terms.brick.one} da ${terms.tile.one}, ${terms.wheat.one} da ${terms.ale.one} y ${terms.ore.one} da ${terms.steel.one}.`,
        },
        quarters: {
          title: `Con ellas abre barrios y ${landmark.many}`,
          text: `${quarters.works} (${terms.tile.one}), ${quarters.fair} (${terms.ale.one}) y ${quarters.watch} (${terms.steel.one}) cuestan ${listAnd(rules.quarterCost.map(number))} cartas. Qué da cada uno, en ${city.titleMany}. En cada barrio cabe su ${landmark.one}, único en la partida: ${number(rules.landmarkCost)} de cada ${good.one}.`,
        },
        edicts: {
          title: `Proclama un ${edict.one} por turno`,
          text: `Hay tres a la vista de todos. Cuestan ${good.count(rules.edictCost)}, y ${number(rules.edictWithoutQuarter)} más si no tienes su barrio.`,
        },
      },
      pointsTitle: 'Qué da puntos',
      /** Two columns. */
      points: [
        [terms.settlement.title, 1],
        [city.title, 2],
        [ruin.title, rules.ruinPoints],
        [`${city.title} con tres barrios`, 2 + rules.thrivingPoints],
        [landmark.title, rules.landmarkPoints],
        ['Laurel', rules.laurelPoints],
        [terms.longest_road.title, 2],
        [terms.largest_army.title, 2],
      ] satisfies [string, number][],
    },
  }
}
