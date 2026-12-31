// Draft of frontend/src/i18n/es/murallas.ts. It moves to the place that the shared seam gives it.
// Neutral Latin American Spanish with "tú". IDs in comments are those of contracts/murallas.md.
import { count, listAnd, number, plural } from '../format'

export type Branch = 'works' | 'fair' | 'watch'
export type Good = 'tile' | 'ale' | 'steel'
export type Rank = 1 | 2 | 3
export type EventFace = 'march' | 'forced_march' | 'muster' | Branch
export type ActionCard =
  | 'road_crew' | 'masons' | 'good_seam' | 'new_route' | 'full_kilns'
  | 'market_day' | 'toll' | 'forced_barter' | 'town_feast' | 'caravan'
  | 'alarm_bell' | 'levy' | 'ambush' | 'scouts' | 'safe_conduct'

interface Who {
  name: string
  me: boolean
}
const did = (who: Who, mine: string, theirs: string) => (who.me ? mine : `${who.name} ${theirs}`)
const to = (who: Who) => (who.me ? 'a ti' : `a ${who.name}`)
const from = (who: Who) => (who.me ? 'de ti' : `de ${who.name}`)
const days = (value: number) => count(value, { one: 'jornada', other: 'jornadas' })
const cards = (value: number) => count(value, { one: 'carta', other: 'cartas' })

const good: Record<Good, string> = { tile: 'azulejos', ale: 'cerveza', steel: 'acero' }
const branch: Record<Branch, string> = { works: 'Obra', fair: 'Feria', watch: 'Guardia' }
const landmark: Record<Branch, string> = {
  works: 'Torre del Reloj',
  fair: 'Lonja Mayor',
  watch: 'Ciudadela',
}
const landmarkThe: Record<Branch, string> = {
  works: 'la Torre del Reloj',
  fair: 'la Lonja Mayor',
  watch: 'la Ciudadela',
}
const rank: Record<Rank, string> = { 1: 'patrulla', 2: 'compañía', 3: 'hueste' }
const card: Record<ActionCard, string> = {
  road_crew: 'Cuadrilla de caminos',
  masons: 'Maestros canteros',
  good_seam: 'Buena veta',
  new_route: 'Nuevo trazado',
  full_kilns: 'Hornos llenos',
  market_day: 'Día de mercado',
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

export const murallas = {
  name: 'Murallas y Estandartes',
  room: {
    summary: 'Desarrolla tus ciudades y defiéndelas de la Mesnada del Cuervo.',
    details: (points: number) =>
      `Ciudades que fabrican, gremios, edictos y estandartes. Se gana con ${number(points)} puntos y la partida es más larga.`,
  },

  good,
  goods: 'Manufacturas',
  branch,
  landmark,
  rank,
  card,

  /** What a card does, on the card and in its dialog (section 9). */
  effect: {
    road_crew: 'En este turno, cada carretera te cuesta solo 1 de madera.',
    masons: 'Repara una ciudad en ruinas o levanta una muralla, gratis.',
    good_seam: 'Elige un terreno con un edificio tuyo y sin ladrón. Recibes lo que producen ahí tus edificios.',
    new_route: 'Cambia de lugar una carretera tuya que tenga una punta suelta.',
    full_kilns: 'Recibes 1 de azulejos, y 1 más por cada muralla tuya.',
    market_day: 'Tu próximo cambio con el banco en este turno te da 2 cartas en vez de 1.',
    toll: 'Cada rival con más cartas que tú te da una al azar.',
    forced_barter: 'Un rival te da hasta 2 cartas de un tipo y tú le das la misma cantidad de otro.',
    town_feast: 'Recibes 2 manufacturas a tu elección.',
    caravan: 'Recibes 1 materia prima por cada tipo de terreno que tocan tus ciudades en pie.',
    alarm_bell: 'Todos tus estandartes se ponen en guardia y pueden actuar en este turno.',
    levy: 'Recluta un estandarte o sube uno de rango, gratis.',
    ambush: 'El estandarte de un rival queda en reposo y baja un rango.',
    scouts: 'La Mesnada avanza o retrocede 2 jornadas.',
    safe_conduct: 'Hasta tu próximo turno no descartas con un 7 y nadie puede quitarte cartas.',
  } satisfies Record<ActionCard, string>,

  branches: {
    title: 'Gremios',
    level: (value: number) => `Nivel ${number(value)} de 4`,
    raise: (which: Branch) => `Mejorar ${branch[which]}`,
    cost: (which: Good, value: number) => `Cuesta ${number(value)} de ${good[which]}.`,
    complete: 'Llegaste al último nivel.',
    needsCity: 'Necesitas una ciudad en pie.',
    needsSite: (which: Branch) =>
      `Con este nivel ganas ${landmarkThe[which]}, pero necesitas una ciudad en pie sin otro hito.`,
    chooseSite: (which: Branch) => `Elige la ciudad para ${landmarkThe[which]}.`,
    ability: {
      works: { name: 'Andamios', text: 'Ciudad, muralla y reparación te cuestan 1 mineral menos.' },
      fair: { name: 'Regateo', text: 'Cambias con el banco por 1 carta menos, con un mínimo de 2.' },
      watch: { name: 'Toque de alba', text: 'En cada turno, el primer estandarte que pones en guardia es gratis.' },
    } satisfies Record<Branch, { name: string; text: string }>,
    fromLevel: (value: number) => `Desde el nivel ${number(value)}`,
    landmark: (which: Branch, holder: Who | null) =>
      holder === null
        ? `${landmark[which]}: la gana quien llegue primero al nivel 3.`
        : `${landmark[which]}: ${holder.me ? 'es tuya' : `es de ${holder.name}`}.`,
  },

  city: {
    wall: 'Muralla',
    buildWall: 'Levantar muralla',
    wallHelp: 'Suma 1 a tu defensa, protege de un saqueo y te deja guardar 2 cartas más con un 7.',
    ruin: 'Ciudad en ruinas',
    repair: 'Reparar ciudad',
    repairHelp: 'En ruinas vale 1 punto y produce como un poblado.',
  },

  banner: {
    title: 'Estandartes',
    one: 'estandarte',
    ready: 'en guardia',
    resting: 'en reposo',
    describe: (value: Rank, ready: boolean) => `${rank[value]} ${ready ? 'en guardia' : 'en reposo'}`,
    left: (value: number) => `Te ${plural(value, { one: 'queda', other: 'quedan' })} ${number(value)}`,
    action: {
      recruit: 'Reclutar',
      promote: 'Subir de rango',
      rally: 'Poner en guardia',
      march: 'Marchar',
      chase: 'Ahuyentar al ladrón',
    },
    free: 'Gratis',
    blocked: {
      rallied: 'Podrá actuar en tu próximo turno.',
      acted: 'Ya actuó en este turno.',
      resting: 'Está en reposo. Ponlo en guardia primero.',
      noPlace: 'No tiene adónde ir.',
    },
  },

  raid: {
    title: 'La Mesnada del Cuervo',
    away: (value: number) => `Llega en ${days(value)}`,
    strength: (value: number) => `Fuerza ${number(value)}`,
    defence: (value: number) => `Defensa ${number(value)}`,
    share: (value: number) => `Tu aporte: ${number(value)}`,
    safe: 'Hoy la isla resistiría.',
    danger: 'Hoy la isla caería.',
    laurels: (value: number) => count(value, { one: 'laurel', other: 'laureles' }),
  },

  eventDie: {
    title: 'Dado de sucesos',
    face: {
      march: 'Marcha',
      forced_march: 'Marcha forzada',
      muster: 'Alarde',
      works: 'Obra',
      fair: 'Feria',
      watch: 'Guardia',
    } satisfies Record<EventFace, string>,
  },

  actions: {
    title: 'Edictos',
    empty: 'No tienes edictos.',
    hand: (value: number) => `${count(value, { one: 'edicto', other: 'edictos' })} de 4`,
    left: (which: Branch, value: number) => `${branch[which]}: ${plural(value, { one: 'queda', other: 'quedan' })} ${number(value)}`,
    play: 'Usar',
    playNamed: (which: ActionCard) => `Usar ${card[which]}`,
    sell: (which: Good) => `Vender por 1 de ${good[which]}`,
    sellNamed: (which: ActionCard) => `Vender ${card[which]}`,
    limit: 'Ya usaste 2 edictos en este turno.',
    useless: 'Ahora no tendría efecto.',
    choose: {
      hex: 'Elige un terreno.',
      city: 'Elige una ciudad.',
      road: 'Elige la carretera que quieres mover.',
      edge: 'Elige su nuevo lugar.',
      place: 'Elige un lugar para reclutar o un estandarte tuyo.',
      enemy: 'Elige un estandarte rival.',
      player: 'Elige un rival.',
      want: '¿Qué quieres recibir?',
      give: '¿Qué das a cambio?',
      goods: 'Elige 2 manufacturas.',
      days: '¿Hacia dónde se mueve la Mesnada?',
      back: 'Retrocede 2 jornadas',
      forward: 'Avanza 2 jornadas',
    },
  },

  turn: {
    mine: {
      sack: 'La Mesnada saquea. Elige una de tus ciudades.',
      retreat: 'Desplazaron a tu estandarte. Elige adónde se retira.',
      firstCity: 'Coloca tu primera ciudad.',
    },
    theirs: {
      sack: (people: string[]) =>
        `Falta que ${listAnd(people)} ${plural(people.length, { one: 'elija', other: 'elijan' })} una ciudad.`,
      retreat: (name: string) => `${name} elige adónde se retira su estandarte.`,
      firstCity: (name: string) => `${name} coloca su primera ciudad.`,
    },
  },

  /** The log, and what a screen reader says. */
  event: {
    event_rolled: (face: EventFace) => `Dado de sucesos: ${murallasFace(face)}.`,
    raid_moved: (moved: number, left: number) =>
      `La Mesnada avanza ${days(moved)}. ${left === 0 ? 'Ataca ahora.' : `Llega en ${days(left)}.`}`,
    raid_held: (strength: number, defence: number) =>
      `La isla resiste: defensa ${number(defence)} contra fuerza ${number(strength)}.`,
    raid_broke: (strength: number, defence: number) =>
      `La Mesnada rompe la defensa: fuerza ${number(strength)} contra ${number(defence)}.`,
    laurel: (who: Who) => `${did(who, 'Ganaste', 'ganó')} un laurel por la mejor defensa.`,
    shared: (people: string[]) => `Mejor defensa: ${listAnd(people)}. No hay laurel y reciben manufacturas.`,
    wall_lost: (who: Who) => `${did(who, 'Perdiste', 'perdió')} una muralla, y la ciudad sigue en pie.`,
    city_ruined: (who: Who) => `${who.me ? 'Tu ciudad' : `Una ciudad de ${who.name}`} quedó en ruinas.`,
    mustered: (who: Who) => `${who.me ? 'Tu estandarte' : `Un estandarte de ${who.name}`} se pone en guardia.`,
    action_drawn: (who: Who, which: Branch) => `${did(who, 'Recibiste', 'recibió')} un edicto de ${branch[which]}.`,
    action_seen: (which: ActionCard) => `Recibiste el edicto ${card[which]}.`,
    action_sold: (who: Who, which: Branch) => `${did(who, 'Vendiste', 'vendió')} un edicto de ${branch[which]}.`,
    action_played: (who: Who, which: ActionCard) => `${did(who, 'Usaste', 'usó')} ${card[which]}.`,
    raised: (who: Who, which: Branch, level: number) =>
      `${did(who, 'Subiste', 'subió')} ${branch[which]} al nivel ${number(level)}.`,
    landmark: (who: Who, which: Branch, previous: Who | null) =>
      `${did(who, 'Ganaste', 'ganó')} ${landmarkThe[which]}.${previous === null ? '' : ` Antes era ${previous.me ? 'tuya' : from(previous)}.`}`,
    wall_built: (who: Who) => `${did(who, 'Levantaste', 'levantó')} una muralla.`,
    repaired: (who: Who) => `${did(who, 'Reparaste', 'reparó')} una ciudad.`,
    recruited: (who: Who) => `${did(who, 'Reclutaste', 'reclutó')} un estandarte.`,
    promoted: (who: Who, value: Rank) => `${did(who, 'Subiste', 'subió')} un estandarte a ${rank[value]}.`,
    rallied: (who: Who) => `${did(who, 'Pusiste', 'puso')} un estandarte en guardia.`,
    marched: (who: Who) => `${did(who, 'Moviste', 'movió')} un estandarte.`,
    displaced: (who: Who, victim: Who) => `${did(who, 'Desplazaste', 'desplazó')} un estandarte ${from(victim)}.`,
    retreated: (who: Who) => `${did(who, 'Retiraste', 'retiró')} su estandarte a otro lugar.`,
    dismissed: (who: Who) => `${who.me ? 'Tu estandarte' : `El estandarte de ${who.name}`} no tenía adónde ir y volvió a la reserva.`,
    chased: (who: Who) => `${did(who, 'Ahuyentaste', 'ahuyentó')} al ladrón.`,
    bartered: (who: Who, victim: Who, amount: number) =>
      amount === 0
        ? `${did(who, 'Pediste', 'pidió')} cartas ${to(victim)}, pero no tenía.`
        : `${did(who, 'Cambiaste', 'cambió')} ${cards(amount)} con ${victim.me ? 'tigo' : victim.name}.`,
  },

  /** The help: one short page for each idea. */
  help: [
    ['Tus ciudades fabrican', 'Una ciudad junto a un cerro, un sembrado o una montaña da 1 materia prima y 1 manufactura: azulejos, cerveza o acero. Empiezas con una ciudad y un poblado.'],
    ['Tres gremios', 'Paga manufacturas para subir Obra, Feria y Guardia. En el nivel 2 ganas una habilidad. Quien llega primero al nivel 3 gana un hito de 2 puntos, y lo pierde si alguien lo supera.'],
    ['El dado de sucesos', 'Se tira junto con los otros dos. Acerca a la Mesnada, pone estandartes en guardia o reparte edictos. Recibes un edicto si tu nivel en ese gremio es igual o mayor que el dado más bajo.'],
    ['Edictos', 'Guardas hasta 4 y usas hasta 2 en cada turno. El que no te sirva se puede vender por una manufactura.'],
    ['Estandartes', 'Recluta uno junto a tus carreteras y ponlo en guardia. En guardia defiende la isla, y desde tu próximo turno puede marchar, desplazar a uno más débil o ahuyentar al ladrón.'],
    ['La Mesnada del Cuervo', 'En la jornada 6 ataca. Su fuerza es la cantidad de ciudades en pie, más los ataques anteriores. Si la isla resiste, quien más aportó gana un laurel de 1 punto. Si cae, quien menos aportó pierde una muralla o una ciudad.'],
    ['Murallas y ruinas', 'La muralla suma a tu defensa, aguanta un saqueo y te deja guardar 2 cartas más con un 7. Una ciudad en ruinas vale 1 punto hasta que la reparas.'],
  ] as const,
}

function murallasFace(face: EventFace): string {
  return murallas.eventDie.face[face]
}
