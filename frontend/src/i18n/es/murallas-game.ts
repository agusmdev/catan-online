import { capitalize, count, listAnd, number, plural } from '../format'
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
  edictCost: number
  freeMarches: number
  ambush: number
  scoutDays: number
  banners: number
  marchSteps: number
  campaigns: number
  attackDay: number
  firstStrength: number
  topStrength: number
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

const days = (value: number) => count(value, { one: 'jornada', other: 'jornadas' })
const points = (value: number) => count(value, { one: 'punto', other: 'puntos' })

/**
 * The expansion Murallas y Estandartes: contracts/murallas.md. Not part of `t`, so that only its
 * games and rooms download it: see `later` in ../es.ts.
 */
export const wallsGame = (terms: Terms, rules: Rules) => {
  const { action_card: edict, banner, city, good, landmark, raid, road, ruin, supply, wall } = terms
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
  const raidName = capitalize(raid.the)
  const standing = `${city.one} en pie`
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
      /** What another round or a 7 does. */
      next: (left: number, hasTarget: boolean) =>
        left > 1
          ? `Ataca en ${days(left)}: 1 por ronda o 7.`
          : hasTarget
            ? 'Con otra ronda o un 7, ataca.'
            : 'Con otra ronda o un 7, pasa de largo.',
      nextShort: (left: number, hasTarget: boolean) =>
        left > 1 ? 'Ronda o 7: +1' : `Ronda o 7: ${hasTarget ? 'ataca' : 'pasa'}`,
      goesFor: (who: Who) => `Va por ${cityOf(who)}`,
      last: 'Último ataque',
      /** On a phone, for some seconds after it. A long name is cut at its end, and never the numbers. */
      resultShort: (who: Who, held: boolean, strength: number, value: number) =>
        `${held ? 'Resistió' : 'Cayó'} (${number(strength)} contra ${number(value)}) ${cityOf(who)}`,
      result: (who: Who, held: boolean, strength: number, value: number) =>
        `${held ? 'Resistió' : 'Cayó'} ${cityOf(who)}: ${number(strength)} contra ${number(value)}`,
      nobody: `No señaló ninguna ${city.one}: pasa de largo.`,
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
      laurel: (who: Who) => `Hoy resiste, y el laurel sería ${of(who)}.`,
      sacked: (missing: number) =>
        `Hoy cae y queda en ruinas. ${plural(missing, { one: 'Falta', other: 'Faltan' })} ${defence(missing)}.`,
      /** Beside the board, in one line. */
      holdsShort: (who: Who) => `Resiste · laurel para ${who.me ? 'ti' : who.name}`,
      fallsShort: (missing: number) =>
        `Cae · ${plural(missing, { one: 'falta', other: 'faltan' })} ${defence(missing)}`,
      /** Where the defence comes from. */
      from: 'Qué la defiende',
      fromNothing: 'Nada la defiende todavía.',
      wall: wall.title,
      watch: quarters.watch,
      banners: (who: Who) => (who.me ? `Tus ${banner.many}` : `${banner.titleMany} de ${who.name}`),
      strengthNote: `Su fuerza empieza en ${number(rules.firstStrength)} y sube 1 con cada ataque, hasta ${number(rules.topStrength)}.`,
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
        const wins = `${laurel.me ? 'ganas' : 'gana'} el laurel${laurel.me ? `: +${points(rules.laurelPoints)}` : ''}.`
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
      prices: `El primer barrio de una ${city.one} cuesta ${number(rules.quarterCost[0])}, el segundo ${number(rules.quarterCost[1])} y el tercero ${number(rules.quarterCost[2])}. Con los tres, la ${city.one} es próspera.`,
    },

    /** The three open edicts. */
    board: {
      title: `Tablón de ${edict.many}`,
      about: `Los ven todos. En tu turno puedes proclamar uno, si tienes su barrio en ${city.a} en pie.`,
      changes: 'Cambian después de cada campaña.',
      proclaim: 'Proclamar',
      proclaimNamed: (card: Edict) => `Proclamar ${edicts[card]}`,
      price: (amount: Amounts) => `Cuesta ${resourceList(terms, amount)}.`,
      canNow: 'Puedes proclamarlo ahora',
      gone: 'Ya proclamados',
      times: (card: Edict, value: number) =>
        `${edicts[card]}${value > 1 ? ` (${number(value)})` : ''}`,
      blocked: {
        waiting: 'Se proclama en tu turno, después de tirar los dados.',
        proclaimed: 'Ya proclamaste uno en este turno.',
        quarter: (which: Quarter) => `Necesitas ${quarters[which]} abierta en ${city.a} en pie.`,
        good: (which: Good) => `Te falta 1 de ${terms[which].one}.`,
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
        quarter: (which: Quarter) => string
        good: (which: Good) => string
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
        needs: `Necesitas ${city.a} en pie: se forma en su terreno.`,
        full: `No hay un terreno libre junto a tus ${city.many}.`,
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
      laurels: (value: number) => count(value, { one: 'laurel', other: 'laureles' }),
      banners: (value: number) => `${banner.count(value)} en el tablero`,
      /** For the results: "1 laurel, 1 ciudad próspera y 1 ciudad en ruinas". */
      result: (had: { laurels: number; landmarks: number; thriving: number; ruins: number }) =>
        listAnd([
          ...(had.laurels ? [count(had.laurels, { one: 'laurel', other: 'laureles' })] : []),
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
      cities: `Las ${city.many}`,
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
          ...(open.length > 0 ? [`barrios: ${listAnd(open.map(one => quarters[one]))}`] : []),
          ...(own ? [landmarks[own]] : []),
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
        `${did(who, 'Ganaste', 'ganó')} un laurel por la defensa: ${points(rules.laurelPoints)}.`,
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
      goal: (value: number) => `Gana quien tenga ${points(value)} en su turno`,
      ideas: {
        workshops: {
          title: 'Los talleres hacen cartas nuevas',
          text: `Cada ${city.one} hace 1 ${good.one} por turno. Pagas 1 de ${terms.wood.one} y 1 carta de su terreno: ${terms.brick.one} da ${terms.tile.one}, ${terms.wheat.one} da ${terms.ale.one} y ${terms.ore.one} da ${terms.steel.one}. Las que tu terreno no da se consiguen con cambios.`,
        },
        quarters: {
          title: `Cada ${city.one} crece por su lado`,
          text: `Abre ${quarters.works} con ${terms.tile.one}, ${quarters.fair} con ${terms.ale.one} y ${quarters.watch} con ${terms.steel.one}: 1, 2 y 3 cartas. En cada barrio cabe ${landmark.a} único de ${points(rules.landmarkPoints)}.`,
        },
        edicts: {
          title: `El tablón de ${edict.many}`,
          text: `Hay tres a la vista de todos. En tu turno puedes proclamar uno por ${number(rules.edictCost)} ${good.one} de su barrio.`,
        },
        siege: {
          title: raid.title,
          text: `Señala a la ${city.one} con más esplendor y avanza 1 jornada en cada ronda y con cada 7. En la jornada ${number(rules.attackDay)} ataca. Son ${number(rules.campaigns)} campañas.`,
        },
        defence: {
          title: 'Quién la defiende',
          text: `${wall.title} (${number(rules.wallDefence)}), ${quarters.watch} (${number(rules.watchDefence)}) y el rango de todos los ${banner.many} en su terreno, de quien sean. Si la salvan otros, el laurel es de quien más ayudó.`,
        },
        banners: {
          title: banner.titleMany,
          text: `Se forman junto a tus ${city.many} y marchan hasta ${number(rules.marchSteps)} terrenos por 1 de ${terms.wheat.one}. ${capitalize(terms.robber.the)} no entra donde hay uno. Suben de rango cuando la ${city.one} resiste.`,
        },
        ruins: {
          title: 'Si cae',
          text: `Queda en ruinas: pierde ${wall.the}, vale 1 punto y produce como ${terms.settlement.a} hasta que la reparas.`,
        },
      },
      pointsTitle: 'Qué da puntos',
      points: [
        `${terms.settlement.title}: ${points(1)}`,
        `${capitalize(standing)}: ${points(2)}`,
        `${ruin.title}: ${points(1)}`,
        `${city.title} próspera: ${points(rules.thrivingPoints)} más`,
        `${landmark.title} en ${city.a} en pie: ${points(rules.landmarkPoints)}`,
        `Laurel: ${points(rules.laurelPoints)}`,
        `${terms.longest_road.title}: ${points(2)}`,
        `${terms.largest_army.title}: ${points(2)}`,
      ],
    },
  }
}
