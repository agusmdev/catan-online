import { capitalize, count, listAnd, number, plural } from '../format'
import type { CardCode, Terms } from '../terms'
import { resourceList } from './game'
import { did, type Who } from './status'

type Branch = 'works' | 'fair' | 'watch'
type Face = 'march' | 'forced_march' | 'muster' | Branch
type Rank = 1 | 2 | 3
type ActionCard =
  | 'road_crew'
  | 'masons'
  | 'good_seam'
  | 'new_route'
  | 'full_kilns'
  | 'market_day'
  | 'toll'
  | 'forced_barter'
  | 'town_feast'
  | 'caravan'
  | 'alarm_bell'
  | 'levy'
  | 'ambush'
  | 'scouts'
  | 'safe_conduct'
type Amounts = Partial<Record<CardCode, number>>
/** The numbers that the texts say. They come from the folder of the expansion. */
interface Rules {
  pointsToWin: number
  levelCost: readonly number[]
  abilityLevel: number
  landmarkLevel: number
  attackDay: number
  mostAttacks: number
  mostLaurels: number
  actionsHeld: number
  actionsPlayed: number
  scoutDays: number
  wallCards: number
}

const days = (value: number) => count(value, { one: 'jornada', other: 'jornadas' })
const cards = (value: number) => count(value, { one: 'carta', other: 'cartas' })
const points = (value: number) => count(value, { one: 'punto', other: 'puntos' })

/**
 * The expansion Murallas y Estandartes: cities and their defence (contracts/murallas.md). Not part of
 * `t`, so that only its games and rooms download it: see `later` in ../es.ts.
 */
export const wallsGame = (terms: Terms, rules: Rules) => {
  const {
    action_card: edict,
    banner,
    city,
    landmark,
    raid,
    road,
    robber,
    ruin,
    supply,
    wall,
  } = terms
  const branches: Record<Branch, string> = {
    works: 'Obra',
    fair: 'Feria',
    watch: 'Guardia',
  }
  const landmarks: Record<Branch, string> = {
    works: 'Torre del Reloj',
    fair: 'Lonja Mayor',
    watch: 'Ciudadela',
  }
  const ranks: Record<Rank, string> = { 1: 'patrulla', 2: 'compañía', 3: 'hueste' }
  const actions: Record<ActionCard, string> = {
    road_crew: `Cuadrilla de ${terms.edge.many}`,
    masons: 'Maestros canteros',
    good_seam: 'Buena veta',
    new_route: 'Nuevo trazado',
    full_kilns: 'Hornos llenos',
    market_day: `Día de ${terms.fair.one}`,
    toll: 'Portazgo',
    forced_barter: 'Trueque forzoso',
    town_feast: 'Fiesta mayor',
    caravan: 'Caravana',
    alarm_bell: 'Toque de rebato',
    levy: 'Leva',
    ambush: 'Emboscada',
    scouts: 'Exploradores',
    safe_conduct: 'Salvoconducto',
  }
  /** "de Ana" or "tuyo" */
  const of = (who: Who) => (who.me ? 'tuyo' : `de ${who.name}`)
  const standing = `${city.one} en pie`
  const raidName = capitalize(raid.the)
  /** "en guardia", "en reposo" */
  const state = (ready: boolean) => (ready ? 'en guardia' : 'en reposo')
  const banners = (value: number) => banner.count(value)

  return {
    summary: `gana quien llega a ${points(rules.pointsToWin)}`,
    branches,
    landmarks,
    actions,
    goods: terms.good.titleMany,

    /** What an action card does, on the card and before it is played (contracts/murallas.md section 9). */
    effect: {
      road_crew: `En este turno, cada ${road.one} te cuesta solo 1 de ${terms.wood.one}.`,
      masons: `Repara ${ruin.a} o levanta ${wall.a}, gratis.`,
      good_seam: `Elige un terreno con número, con un edificio tuyo y sin ${robber.one}. Recibes lo que producen ahí tus edificios.`,
      new_route: `Cambia de lugar ${road.a} ${road.agree('tuy')} que tenga una punta suelta.`,
      full_kilns: `Recibes 1 de ${terms.tile.one}, y 1 más por cada ${wall.one} ${wall.agree('tuy')}.`,
      market_day: `Tu próximo cambio con ${supply.the} en este turno te da 2 cartas en vez de 1.`,
      toll: 'Cada rival con más cartas que tú te da una al azar.',
      forced_barter:
        'Un rival te da hasta 2 cartas de un tipo, y tú le das la misma cantidad de otro.',
      town_feast: `Recibes 2 ${terms.good.many} a tu elección.`,
      caravan: `Recibes 1 ${terms.resource.one} por cada tipo de terreno que tocan tus ${city.many} en pie.`,
      alarm_bell: `Tus ${banner.many} que todavía no actuaron se ponen en guardia y pueden actuar en este turno.`,
      levy: `Recluta ${banner.a} o sube uno de rango, gratis.`,
      ambush: `${capitalize(banner.the)} de un rival queda en reposo y baja un rango.`,
      scouts: `${raidName} avanza o retrocede ${days(rules.scoutDays)}.`,
      safe_conduct: `Hasta tu próximo turno no descartas con un 7 y nadie puede quitarte cartas. No protege de ${raid.the}.`,
    } satisfies Record<ActionCard, string>,

    sack: {
      own: `${raidName} entró: elige qué ${city.one} paga`,
      other: (names: string[]) =>
        `${listAnd(names)} ${plural(names.length, { one: 'elige', other: 'eligen' })} qué ${city.one} paga`,
    },
    retreat: {
      own: `Desplazaron tu ${banner.one}: elige a dónde se retira`,
      other: (name: string) => `${name} elige a dónde se retira su ${banner.one}`,
    },
    /** The first round of the setup places a city (R-MUR-6). */
    setup: {
      city: {
        own: `Coloca tu primera ${city.one}.`,
        other: (name: string) => `${name} coloca su primera ${city.one}.`,
      },
      road: {
        own: `Coloca ${road.a} junto a esa ${city.one}.`,
        other: (name: string) => `${name} coloca ${road.a}.`,
      },
    },

    /** The three branches, under the prices of the pieces. */
    branch: {
      title: 'Gremios',
      level: (value: number) => `Nivel ${number(value)} de ${number(rules.levelCost.length)}`,
      raise: 'Subir',
      raiseNamed: (which: Branch, level: number) =>
        `Subir ${branches[which]} al nivel ${number(level)}`,
      cost: (value: Amounts) => `Cuesta ${resourceList(terms, value)}.`,
      top: 'Llegaste al último nivel.',
      waits: 'Se sube en tu turno, después de tirar los dados.',
      needsCity: `Necesitas ${city.a} en pie.`,
      needsSite: (which: Branch) =>
        `Con este nivel ganas ${landmark.the} ${landmarks[which]}, pero necesitas ${city.a} en pie sin otro ${landmark.one}.`,
      takes: (which: Branch) => `Con este nivel ganas ${landmark.the}: ${landmarks[which]}.`,
      ability: {
        works: {
          name: 'Andamios',
          text: `${city.title}, ${wall.one} y reparación te cuestan 1 de ${terms.ore.one} menos.`,
        },
        fair: {
          name: 'Regateo',
          text: `Cambias con ${supply.the} por 1 carta menos, con un mínimo de 2.`,
        },
        watch: {
          name: 'Toque de alba',
          text: `En cada turno, el primer ${banner.one} que pones en guardia es gratis.`,
        },
      } satisfies Record<Branch, { name: string; text: string }>,
      hasAbility: 'activo',
      fromLevel: `desde el nivel ${number(rules.abilityLevel)}`,
      landmark: (which: Branch, holder: Who | null, inRuins: boolean) =>
        `${landmarks[which]}: ${
          holder === null
            ? `2 puntos para quien llegue primero al nivel ${number(rules.landmarkLevel)}`
            : `${holder.me ? 'es tuya' : `es de ${holder.name}`}${inRuins ? ', y no da puntos mientras esté en ruinas' : ''}`
        }.`,
      /** What `supply_trade` says of a rate that the ability gives. */
      rate: 'Tu Regateo',
    },

    /**
     * What goes on a place of the board: the row, the question, the button. A screen reader hears the
     * button before the name: "Reclutar estandarte nuevo".
     */
    piece: {
      recruit: {
        name: `${banner.title} nuevo`,
        ask: `Elige dónde se forma tu ${banner.one}`,
        trial: `¿${capitalize(banner.a)} aquí?`,
        confirm: 'Reclutar',
        needs: `Necesitas una esquina libre junto a ${road.a} ${road.agree('tuy')}.`,
      },
      promote: {
        name: `Rango de ${banner.one}`,
        ask: `Elige qué ${banner.one} sube de rango`,
        trial: '¿Subir este?',
        confirm: 'Subir',
        needs: `Tus ${banner.many} ya tienen el rango más alto.`,
      },
      rally: {
        name: `${banner.title} en reposo`,
        ask: `Elige qué ${banner.one} se pone en guardia`,
        trial: '¿Poner este en guardia?',
        confirm: 'Alertar',
        needs: `Tus ${banner.many} ya están en guardia.`,
      },
      march: {
        name: `${banner.title} en guardia`,
        ask: `Elige qué ${banner.one} marcha`,
        askTo: 'Elige a dónde marcha',
        trial: '¿Marchar hasta aquí?',
        confirm: 'Mover',
      },
      chase: {
        name: robber.title,
        ask: `Elige qué ${banner.one} ahuyenta ${robber.toThe}`,
        trial: `¿Ahuyentar ${robber.toThe} con este?`,
        confirm: 'Ahuyentar',
        needs: `Necesitas ${banner.a} que pueda actuar junto ${robber.toThe}.`,
      },
      wall: {
        name: wall.title,
        ask: `Elige qué ${city.one} rodea ${wall.the}`,
        trial: `¿${capitalize(wall.a)} aquí?`,
        confirm: 'Levantar',
        needs: `Necesitas ${city.a} en pie sin ${wall.one}.`,
      },
      repair: {
        name: ruin.title,
        ask: `Elige qué ${city.one} reparas`,
        trial: '¿Reparar esta?',
        confirm: 'Reparar',
      },
      /** Why none can march or chase. */
      idle: `Ningún ${banner.one} tuyo puede actuar ahora: está en reposo, o se puso en guardia en este turno.`,
      noWay: `Tus ${banner.many} no tienen a dónde marchar.`,
      site: (which: Branch) => ({
        ask: `Elige la ${city.one} para la ${landmarks[which]}`,
        trial: `¿La ${landmarks[which]} aquí?`,
        confirm: 'Subir nivel',
      }),
      yield: {
        ask: `${raidName} entró. Elige qué ${city.one} paga`,
        trial: '¿Que pague esta?',
        confirm: 'Que pague',
      },
      withdraw: {
        ask: `Elige a dónde se retira tu ${banner.one}`,
        trial: '¿Retirarse aquí?',
        confirm: 'Retirarse',
      },
      firstCity: {
        ask: `Coloca tu primera ${city.one}`,
        trial: `¿${capitalize(city.a)} aquí?`,
        confirm: 'Construir',
      },
      masons: {
        ask: `Elige ${city.a}: se repara, o recibe ${wall.a}`,
        trial: '¿Trabajar aquí?',
        confirm: 'Jugar',
      },
      seam: { ask: 'Elige qué terreno produce', trial: '¿Producir aquí?', confirm: 'Jugar' },
      newRoute: {
        ask: `Elige la ${road.one} que cambia de lugar`,
        askTo: 'Elige su nuevo lugar',
        trial: '¿Llevarla aquí?',
        confirm: 'Jugar',
      },
      levy: {
        ask: `Elige un lugar para reclutar, o ${banner.a} tuyo para subirlo`,
        trial: '¿Aquí?',
        confirm: 'Jugar',
      },
      ambush: {
        ask: `Elige ${banner.a} de un rival`,
        trial: '¿Emboscar a este?',
        confirm: 'Jugar',
      },
    },

    /** The action cards in hand. */
    hand: {
      title: edict.titleMany,
      empty: `No tienes ${edict.many}. Llegan con el dado de sucesos, a quien sube sus gremios.`,
      played: (value: number) =>
        `Jugaste ${number(value)} de ${number(rules.actionsPlayed)} en este turno.`,
      most: `Puedes tener hasta ${number(rules.actionsHeld)}.`,
      of: (which: Branch) => `De ${branches[which]}`,
      copies: (value: number) => `${number(value)} iguales`,
      play: 'Jugar',
      playNamed: (card: ActionCard) => `Jugar ${actions[card]}`,
      sell: 'Vender',
      sellNamed: (card: ActionCard) => `Vender ${actions[card]}`,
      decks: (left: Record<Branch, number>) =>
        `Quedan en los mazos: ${listAnd(
          (['works', 'fair', 'watch'] as const).map(
            which => `${number(left[which])} de ${branches[which]}`
          )
        )}.`,
      blocked: {
        waiting: 'Se juega en tu turno, después de tirar los dados.',
        limit: `Ya jugaste ${edict.count(rules.actionsPlayed)} en este turno.`,
        road_crew: `Ya vale en este turno, o no te quedan ${road.many}.`,
        masons: `No tienes ${ruin.many} ni ${city.many} sin ${wall.one}.`,
        good_seam: 'Ningún terreno tuyo daría cartas ahora.',
        new_route: `No tienes ${road.many} con una punta suelta que puedan cambiar de lugar.`,
        full_kilns: `No quedan ${terms.tile.one} en ${supply.the}.`,
        market_day: `Ya vale para tu próximo cambio.`,
        toll: 'Ningún rival tiene más cartas que tú.',
        forced_barter: 'Necesitas 2 cartas iguales, y un rival con cartas.',
        town_feast: `No quedan ${terms.good.many} en ${supply.the}.`,
        caravan: `${capitalize(supply.the)} no tiene lo que darían tus ${city.many}.`,
        alarm_bell: `Todos tus ${banner.many} ya pueden actuar, o ya actuaron.`,
        levy: `No tienes dónde reclutar, ni ${banner.a} que pueda subir.`,
        ambush: `Ningún rival tiene ${banner.a} que pierda algo.`,
        scouts: `${raidName} no se puede mover.`,
        safe_conduct: 'Ya estás bajo su protección.',
      } satisfies Record<ActionCard | 'waiting' | 'limit', string>,
      noSale: (good: 'tile' | 'ale' | 'steel') =>
        `No se vende: no queda ${terms[good].one} en ${supply.the}.`,
      dialog: {
        play: (card: ActionCard) => `¿Jugar ${actions[card]}?`,
        sell: (card: ActionCard) => `¿Vender ${actions[card]}?`,
        sale: (good: 'tile' | 'ale' | 'steel') =>
          `Vuelve a su mazo y recibes 1 de ${terms[good].one}. No cuenta entre los ${number(rules.actionsPlayed)} que puedes jugar.`,
        cancel: 'Cancelar',
        rival: '¿A quién?',
        rivalCards: (name: string, value: number) => `${name}, ${cards(value)}`,
        want: '¿Qué quieres recibir?',
        give: '¿Qué das a cambio?',
        barter: (name: string, get: CardCode, give: CardCode) =>
          `Pides hasta 2 de ${terms[get].one} a ${name} y das la misma cantidad de ${terms[give].one}. Si no tiene, no se mueve nada.`,
        feast: 'Elige 2',
        way: `¿Hacia dónde va ${raid.the}?`,
        back: `Retrocede ${days(rules.scoutDays)}`,
        forward: `Avanza ${days(rules.scoutDays)}`,
        /** What the way would do. */
        reaches: (day: number) =>
          `Queda en la jornada ${number(day)} de ${number(rules.attackDay)}.`,
      },
    },

    /** The raid, in the sheet beside the board and in the strip of a phone. */
    raid: {
      title: raid.title,
      day: (value: number) => `Jornada ${number(value)} de ${number(rules.attackDay)}`,
      away: (value: number) =>
        `${plural(value, { one: 'Falta', other: 'Faltan' })} ${days(value)} para el ataque.`,
      awayShort: (value: number) => days(value),
      strength: 'Fuerza',
      defence: 'Defensa',
      strengthOf: (value: number, attacks: number) =>
        `Fuerza ${number(value)}: las ${city.many} en pie de la isla${attacks > 0 ? ` y ${number(Math.min(rules.mostAttacks, attacks))} por ataques anteriores` : ''}.`,
      against: 'contra',
      /** For the strip of a phone. */
      holds: 'Resiste',
      falls: 'Cae',
      mine: (value: number) => `Tú: ${number(value)}`,
      safe: 'Hoy la isla resiste',
      danger: 'Hoy la isla cae',
      versus: (strength: number, defence: number) =>
        `Fuerza ${number(strength)} contra defensa ${number(defence)}.`,
      shares: 'Qué aporta cada uno',
      share: (name: string, value: number) => `${name} aporta ${number(value)}`,
      ownShare: (value: number) => `Tu aporte: ${number(value)}`,
      best: 'ganaría un laurel',
      tied: `recibiría ${terms.good.many}`,
      worst: 'sería saqueado',
      limit: (value: number) => `Con un 7 descartas si tienes más de ${cards(value)}.`,
      protected: 'Tu Salvoconducto te protege hasta tu próximo turno.',
      roadCrew: `Tus ${road.many} cuestan solo 1 de ${terms.wood.one} en este turno.`,
      marketDay: `Tu próximo cambio con ${supply.the} da 2 cartas.`,
    },

    /** The numbers of a player. */
    seat: {
      title: 'Jugadores',
      levels: (levels: Record<Branch, number>) =>
        listAnd(
          (['works', 'fair', 'watch'] as const).map(
            which => `${branches[which]} ${number(levels[which])}`
          )
        ),
      branch: (which: Branch, level: number) => `${branches[which]}: nivel ${number(level)}`,
      laurels: (value: number) => count(value, { one: 'laurel', other: 'laureles' }),
      share: (value: number) => `Aporta ${number(value)} a la defensa`,
      banners: (ready: number, all: number) => `${banners(all)}, ${number(ready)} en guardia`,
      actions: (value: number) => edict.count(value),
      protected: 'Con Salvoconducto',
    },

    die: {
      title: 'Dado de sucesos',
      face: {
        march: 'marcha',
        forced_march: 'marcha forzada',
        muster: 'alarde',
        works: branches.works,
        fair: branches.fair,
        watch: branches.watch,
      } satisfies Record<Face, string>,
      shows: (face: string) => `Dado de sucesos: ${face}`,
    },

    /** What the flat board shows, for who does not see it. `colour` is the word for a player. */
    board: {
      title: `${wall.titleMany}, ${landmark.many} y ${banner.many}`,
      banner: (colour: string, rank: Rank, ready: boolean, canAct: boolean, place: string) =>
        `${banner.title} ${colour}, ${ranks[rank]} ${state(ready)}${canAct ? ', puede actuar' : ''}: ${place}`,
      wall: (colour: string, place: string) => `${wall.title} ${colour}: ${place}`,
      ruin: (colour: string, place: string) => `${ruin.title}, ${colour}: ${place}`,
      landmark: (which: Branch, colour: string, place: string) =>
        `${landmarks[which]}, ${colour}: ${place}`,
    },

    event: {
      event_rolled: (face: Face) =>
        ({
          march: `Dado de sucesos: ${raid.the} avanza.`,
          forced_march: `Dado de sucesos: ${raid.the} avanza a marchas forzadas.`,
          muster: 'Dado de sucesos: alarde.',
          works: `Dado de sucesos: ${branches.works}.`,
          fair: `Dado de sucesos: ${branches.fair}.`,
          watch: `Dado de sucesos: ${branches.watch}.`,
        })[face],
      raid_moved: (day: number) =>
        day >= rules.attackDay
          ? `${raidName} llega: ataca ahora.`
          : `${raidName} está en la jornada ${number(day)} de ${number(rules.attackDay)}.`,
      raid_attacked: (strength: number, defence: number, held: boolean) =>
        `${raidName} atacó con fuerza ${number(strength)} contra ${number(defence)}: ${held ? 'la defensa resistió' : 'la defensa cayó'}.`,
      laurel_won: (who: Who) => `${did(who, 'Ganaste', 'ganó')} un laurel por la mejor defensa.`,
      cards_taken: (who: Who, taken: Amounts) =>
        `${did(who, 'Tomaste', 'tomó')} ${resourceList(terms, taken)} de ${supply.the}.`,
      wall_lost: (who: Who) =>
        `${did(who, 'Perdiste', 'perdió')} ${wall.a}, y la ${city.one} sigue en pie.`,
      city_ruined: (who: Who) => `Una ${city.one} ${who.me ? 'tuya' : of(who)} quedó en ruinas.`,
      banner_mustered: (who: Who) => `${capitalize(banner.a)} ${of(who)} se puso en guardia.`,
      action_drawn: (who: Who, card: string) =>
        `${did(who, 'Recibiste', 'recibió')} ${edict.the} ${card}.`,
      action_drawn_hidden: (who: Who, which: Branch) =>
        `${did(who, 'Recibiste', 'recibió')} ${edict.a} de ${branches[which]}.`,
      action_sold: (who: Who, card: string) =>
        `${did(who, 'Vendiste', 'vendió')} ${edict.the} ${card}.`,
      action_sold_hidden: (who: Who, which: Branch) =>
        `${did(who, 'Vendiste', 'vendió')} ${edict.a} de ${branches[which]}.`,
      action_played: (who: Who, card: string) =>
        `${did(who, 'Jugaste', 'jugó')} ${edict.the} ${card}.`,
      branch_raised: (who: Who, which: Branch, level: number) =>
        `${did(who, 'Subiste', 'subió')} ${branches[which]} al nivel ${number(level)}.`,
      landmark_taken: (who: Who, name: string, previous: Who | null) =>
        `${did(who, 'Conseguiste', 'consiguió')} ${landmark.the}: ${name}.${
          previous === null ? '' : ` Antes era ${previous.me ? 'tuyo' : `de ${previous.name}`}.`
        }`,
      wall_built: (who: Who) => `${did(who, 'Levantaste', 'levantó')} ${wall.a}.`,
      city_repaired: (who: Who) => `${did(who, 'Reparaste', 'reparó')} ${ruin.a}.`,
      banner_recruited: (who: Who) => `${did(who, 'Reclutaste', 'reclutó')} ${banner.a}.`,
      banner_promoted: (who: Who, rank: Rank) =>
        `${did(who, 'Subiste', 'subió')} ${banner.a} de rango: ahora es ${ranks[rank]}.`,
      banner_rallied: (who: Who) => `${did(who, 'Pusiste', 'puso')} en guardia ${banner.a}.`,
      banner_marched: (who: Who) => `${capitalize(banner.a)} ${of(who)} marchó.`,
      banner_displaced: (who: Who) => `Desplazaron ${banner.a} ${of(who)}.`,
      banner_retreated: (who: Who) => `${capitalize(banner.a)} ${of(who)} se retiró.`,
      banner_dismissed: (who: Who) =>
        `${capitalize(banner.a)} ${of(who)} no tenía a dónde ir y volvió con ${who.me ? 'los tuyos' : 'los suyos'}.`,
      robber_chased: (who: Who) => `${did(who, 'Ahuyentaste', 'ahuyentó')} ${robber.toThe}.`,
      bartered: (who: Who, victim: Who, get: Amounts, give: Amounts, wanted: CardCode) => {
        const whom = victim.me ? 'contigo' : `con ${victim.name}`
        return resourceList(terms, get)
          ? `${did(who, 'Trocaste', 'trocó')} ${whom} ${resourceList(terms, give)} por ${resourceList(terms, get)}.`
          : `${did(who, 'Pediste', 'pidió')} ${terms[wanted].one} en un trueque ${whom}, pero no había.`
      },
      banner_ambushed: (who: Who) => `${capitalize(banner.a)} ${of(who)} cayó en una emboscada.`,
      road_moved: (who: Who) => `${did(who, 'Cambiaste', 'cambió')} de lugar ${road.a}.`,
    },

    /** The help: seven ideas, for the room and for the game. */
    help: {
      goal: `Gana quien llega a ${points(rules.pointsToWin)}`,
      ideas: {
        goods: {
          title: `Tus ${city.many} fabrican`,
          text: `${capitalize(city.a)} junto a ${terms.hills.a}, ${terms.fields.a} o ${terms.mountains.a} da 1 ${terms.resource.one} y 1 ${terms.good.one}: ${terms.tile.one}, ${terms.ale.one} o ${terms.steel.one}. Empiezas con ${city.a} y ${terms.settlement.a}.`,
        },
        branches: {
          title: 'Tres gremios',
          text: `Paga ${terms.good.many} para subir ${branches.works}, ${branches.fair} y ${branches.watch}. En el nivel ${number(rules.abilityLevel)} ganas una habilidad. Quien llega primero al nivel ${number(rules.landmarkLevel)} gana ${landmark.a} de 2 puntos, y lo pierde si alguien lo supera.`,
        },
        die: {
          title: 'El dado de sucesos',
          text: `Se tira junto con los otros dos. Acerca a ${raid.the}, pone ${banner.many} en guardia o reparte ${edict.many}. Recibes uno si tu nivel en ese gremio es igual o mayor que el más bajo de los otros dos dados.`,
        },
        actions: {
          title: edict.titleMany,
          text: `Guardas hasta ${number(rules.actionsHeld)} y juegas hasta ${number(rules.actionsPlayed)} en cada turno. El que no te sirva se vende por 1 ${terms.good.one} de su gremio.`,
        },
        banners: {
          title: banner.titleMany,
          text: `Recluta uno junto a tus ${road.many} y ponlo en guardia: así defiende la isla. Desde tu próximo turno puede marchar, desplazar a uno más débil o ahuyentar ${robber.toThe}. Después de actuar queda en reposo.`,
        },
        raid: {
          title: raid.title,
          text: `En la jornada ${number(rules.attackDay)} ataca. Su fuerza es la cantidad de ${city.many} en pie, más 1 por cada ataque anterior, hasta ${number(rules.mostAttacks)}. Si la isla resiste, quien más aportó gana un laurel de 1 punto; si empatan, reciben ${terms.good.many}. Si cae, quien menos aportó pierde ${wall.a}, o una de sus ${city.many} queda en ruinas.`,
        },
        walls: {
          title: `${wall.titleMany} y ruinas`,
          text: `${capitalize(wall.the)} suma 1 a tu defensa, aguanta un saqueo y te deja guardar ${cards(rules.wallCards)} más con un 7. ${capitalize(ruin.a)} vale 1 punto y produce como ${terms.settlement.a} hasta que la reparas.`,
        },
      },
      pointsTitle: 'Qué da puntos',
      points: [
        `${terms.settlement.title}: ${points(1)}`,
        `${capitalize(standing)}: ${points(2)}`,
        `${ruin.title}: ${points(1)}`,
        `${landmark.title} en ${city.a} en pie: ${points(2)}`,
        `Laurel: ${points(1)}, hasta ${number(rules.mostLaurels)} laureles`,
        `${terms.longest_road.title}: ${points(2)}`,
      ],
    },
  }
}
