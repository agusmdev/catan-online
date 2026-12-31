import { capitalize, count, listAnd, number, plural } from '../format'
import type { ResourceCode, Terms } from '../terms'
import { did, type Who } from './status'

type Scenario =
  | 'open_road'
  | 'duel'
  | 'fair'
  | 'river_mills'
  | 'lanterns'
  | 'coast_fires'
  | 'workshops'
type ChronicleCode =
  | 'fair_wind'
  | 'soft_rain'
  | 'road_crew'
  | 'amnesty'
  | 'deep_vein'
  | 'merchantmen'
  | 'open_hand'
/** What each player received: coins or lanterns. */
type Shares = { who: Who; count: number }[]

const coins = (value: number) => count(value, { one: 'moneda', other: 'monedas' })
const lanterns = (value: number) => count(value, { one: 'farol', other: 'faroles' })
const beacons = (value: number) => count(value, { one: 'fogata', other: 'fogatas' })
const favours = (value: number) => count(value, { one: 'favor', other: 'favores' })
const raiders = (value: number) => count(value, { one: 'saqueador', other: 'saqueadores' })
const cards = (value: number) => count(value, { one: 'carta', other: 'cartas' })
const steps = (value: number) => count(value, { one: 'paso', other: 'pasos' })
const points = (value: number) => count(value, { one: 'punto', other: 'puntos' })
const gifts = (value: number) => count(value, { one: 'regalo', other: 'regalos' })

/** "Ana recibe 2 monedas y tú recibes 1 moneda" */
const shared = (shares: Shares, thing: (value: number) => string) =>
  listAnd(shares.map(({ who, count: value }) => `${did(who, 'recibes', 'recibe')} ${thing(value)}`))

/** The workshops, by their number in the contract. */
const WORKSHOPS = [
  'la alfarería',
  'el telar',
  'la encuadernación',
  'la tonelería',
  'la vidriería',
  'la herrería',
]
const GOODS = ['vasijas', 'telas', 'libros', 'barriles', 'vidrios', 'herrajes']
const workshop = (id: number) => WORKSHOPS[id]

/** The expansion Caravanas y Fronteras: contracts/caravanas.md. */
export const caravanas = (terms: Terms) => {
  const good = (resource: ResourceCode) => terms[resource].one
  return {
    name: 'Caravanas y Fronteras',
    about:
      'Escenarios de comercio, viajes y defensa de la costa, y pequeñas variantes para la partida de siempre.',
    scenario: 'Escenario',
    variant: 'Variantes',
    needsVariant: 'Este escenario necesita al menos una variante.',
    playersNote: 'Este escenario es solo para dos.',
    scenarios: {
      open_road: {
        name: 'Camino abierto',
        about: 'La isla de siempre, con las variantes que elijas.',
        goal: 'Gana quien llega a 10 puntos.',
        help: ['Se juega como siempre. Las variantes que elegiste cambian los detalles.'],
      },
      duel: {
        name: 'Duelo de sendas',
        about:
          'Para dos: colonos libres crecen entre ustedes, y quien va por detrás recibe favores.',
        goal: 'Gana quien llega a 10 puntos.',
        help: [
          'Los colonos libres no son de nadie, pero ocupan lugar.',
          'Con dados iguales, quien tiene el turno coloca una pieza de los colonos.',
          'Si empiezas tu turno por detrás, recibes 1 favor, o 2 si te faltan 3 puntos o más. Puedes guardar 5.',
          'Con 1 favor mandas al ladrón al desierto. Con 2 tomas una carta de la reserva.',
        ],
      },
      fair: {
        name: 'La feria errante',
        about:
          'Compra y vende con monedas. Los precios cambian con cada trato y la feria no se queda quieta.',
        goal: 'Gana quien llega a 12 puntos.',
        help: [
          'Vende una carta a su precio, o cómprala por una moneda más. Cada venta baja el precio y cada compra lo sube.',
          'Puedes hacer 3 tratos por turno, o 5 si tienes un edificio en la feria.',
          'En cada ronda la feria pasa al siguiente hexágono: ahí cada poblado gana 2 monedas y cada ciudad, 4.',
          'Una carta de privilegio vale 1 punto. La primera cuesta 14 monedas, la segunda 18 y la tercera 22.',
        ],
      },
      river_mills: {
        name: 'Molinos del río',
        about: 'Cruza el río con puentes, levanta molinos en la orilla y pesca regalos en el lago.',
        goal: 'Gana quien llega a 11 puntos.',
        help: [
          'Por el río solo pasan puentes. Un puente cuesta 2 maderas y 1 arcilla, y cuenta como carretera.',
          'Un molino va junto a un edificio tuyo en la orilla. Cuesta 2 maderas, 1 de cereales y 1 mineral, vale 1 punto y te deja comerciar 3 por 1. Tienes 2.',
          'Quien junta 2 puentes es Guardián de los puentes y gana 2 puntos, hasta que alguien tenga más.',
          'Con dados iguales el lago da regalos: 1 carta a elección por poblado y 2 por ciudad.',
        ],
      },
      lanterns: {
        name: 'La caravana de los faroles',
        about: 'Una sola caravana recorre la isla. Puja en secreto para decidir su camino.',
        goal: 'Gana quien llega a 12 puntos.',
        help: [
          'Al empezar cada ronda todos pujan a la vez, con 0 a 5 cartas. Solo paga quien gana.',
          'Quien gana guía la caravana, un paso por cada carta que pujó como máximo.',
          'Cada paso por una carretera da 1 farol a su dueño. Al acampar, el poblado de esa encrucijada recibe 2 y la ciudad 3; los edificios a un paso reciben 1.',
          'Los hexágonos junto al campamento dan una carta más por edificio.',
          'Cada 6 faroles valen 1 punto. Con 5 o 6 jugadores, cada 3.',
        ],
      },
      coast_fires: {
        name: 'Fuegos en la costa',
        about:
          'Llegan saqueadores por mar. Recluta jinetes, échalos y enciende fogatas en la costa.',
        goal: 'Gana quien llega a 12 puntos.',
        help: [
          'Con 4 o menos, o con 10 o más, una barca llega a un hexágono de la costa y deja un saqueador.',
          'Con 2 saqueadores un hexágono no produce. Si llega otra barca, saquean y se van: quien tiene un edificio ahí pierde una carta.',
          'Un jinete cuesta 1 lana y 1 mineral. Tienes 3. En cada turno cada uno cabalga 2 caminos a campo abierto, o 5 si todos tienen carretera.',
          'Al llegar junto a un hexágono, el jinete echa a un saqueador y ganas una carta de esa tierra.',
          'Quien echa al último enciende ahí su fogata: vale 1 punto mientras arde. La próxima barca la apaga.',
        ],
      },
      workshops: {
        name: 'La ronda de los talleres',
        about:
          'Une los talleres llevando encargos en tu carro. Cobra, mejora el carro y empiedra tus carreteras.',
        goal: 'Gana quien llega a 14 puntos.',
        help: [
          'En cada turno tu carro tiene fuerza para el camino: 6, 8 o 10 según su nivel.',
          'Un paso cuesta 3 sin carretera, 2 por una carretera y 1 si está empedrada.',
          'Carga un encargo en el taller donde empieza y llévalo a su destino para cobrar sus monedas.',
          'La primera vez que unes dos talleres ganas 1 punto. Si los unes todos cierras la ronda y ganas 2 más.',
          'Al entregar, cada rival con carreteras en tu camino cobra 1 moneda de la reserva.',
          'Mejorar el carro cuesta 1 madera, 1 lana y 1 mineral. Empedrar una carretera tuya, 1 arcilla. Con 4 monedas compras una carta.',
        ],
      },
    } satisfies Record<Scenario, { name: string; about: string; goal: string; help: string[] }>,
    variants: {
      chronicles: {
        name: 'Crónicas del camino',
        about:
          'Un mazo de 36 cartas reemplaza los dados. Cuando un número se repite, gira la rueda de sucesos.',
      },
      gentle_robber: {
        name: 'Ladrón compasivo',
        about: 'A quien va último no le roban, y su hexágono todavía le da 1 carta.',
      },
      harbour_guild: {
        name: 'Gremio de puertos',
        about:
          'Tener 2 puertos distintos vale 1 punto, y 3 o más valen 2. Se gana con 1 punto más.',
      },
    },

    /** The panel of the scenario beside the board. */
    panel: {
      title: 'Escenario',
      help: 'Cómo se juega',
      coins,
      lanterns,
      beacons,
      favours,
      ofLanterns: (have: number, each: number) =>
        `${number(have % each)} de ${number(each)} para 1 punto`,
      charters: (value: number) =>
        count(value, { one: 'carta de privilegio', other: 'cartas de privilegio' }),
      joined: (value: number) =>
        count(value, { one: 'par de talleres unido', other: 'pares de talleres unidos' }),
      round: 'Cerró la ronda',
      mills: (value: number) => count(value, { one: 'molino', other: 'molinos' }),
      bridges: (value: number) => count(value, { one: 'puente', other: 'puentes' }),
      riders: (value: number) => count(value, { one: 'jinete', other: 'jinetes' }),
      wagon: (level: number) => `Carro de nivel ${number(level)}`,
      strength: (value: number) => `Fuerza: ${number(value)}`,
      keeper: 'Guardián de los puentes',
      nextChronicle: (name: string) => `Próximo suceso: ${name}`,
      drawnChronicles: (totals: number[]) =>
        totals.length === 0
          ? 'Las crónicas están recién barajadas'
          : `Números de este capítulo: ${listAnd(totals.map(number))}`,
      deals: (left: number) =>
        left === 0
          ? 'Ya no te quedan tratos'
          : `Te ${plural(left, { one: 'queda', other: 'quedan' })} ${count(left, { one: 'trato', other: 'tratos' })}`,
      price: (resource: ResourceCode, value: number) =>
        `${capitalize(good(resource))}: ${coins(value)}`,
      orders: 'Encargos abiertos',
      closedOrders: (value: number) =>
        `${count(value, { one: 'encargo más', other: 'encargos más' })} por abrir`,
      load: 'En tu carro',
      emptyWagon: 'Tu carro va vacío',
      order: (origin: number, destination: number, pay: number) =>
        `${capitalize(GOODS[origin])} de ${workshop(origin)} a ${workshop(destination)}: ${coins(pay)}`,
    },

    /** The buttons of the action phase. */
    act: {
      title: 'Caravanas',
      sell: (resource: ResourceCode, price: number) =>
        `Vender ${good(resource)} por ${coins(price)}`,
      buy: (resource: ResourceCode, price: number) =>
        `Comprar ${good(resource)} por ${coins(price)}`,
      charter: (price: number) => `Comprar un privilegio por ${coins(price)}`,
      bridge: 'Puente',
      mill: 'Molino',
      recruit: 'Jinete',
      ride: 'Cabalgar',
      drive: 'Mover el carro',
      loadOrder: (origin: number, destination: number) =>
        `Cargar ${GOODS[origin]} para ${workshop(destination)}`,
      raise: 'Mejorar el carro',
      pave: 'Empedrar',
      buyWithCoins: (resource: ResourceCode) => `Comprar ${good(resource)} por 4 monedas`,
      banish: 'Mandar al ladrón al desierto (1 favor)',
      askFavour: (resource: ResourceCode) => `Pedir ${good(resource)} (2 favores)`,
    },

    /** What to do on the board, in the bar of placing. */
    place: {
      bridge: 'Elige dónde va el puente',
      mill: 'Elige dónde va el molino',
      recruit: 'Elige dónde sale el jinete',
      rideFrom: 'Elige un jinete',
      rideTo: 'Elige adónde cabalga',
      drive: 'Elige por dónde sigue el carro',
      pave: 'Elige qué carretera empiedras',
      lead: 'Elige por dónde sigue la caravana',
      settlers: 'Elige dónde crecen los colonos',
    },

    bid: {
      title: 'Puja por la caravana',
      about:
        'Elige de 0 a 5 cartas. Nadie ve tu puja hasta que todos hayan pujado, y solo paga quien gana.',
      send: (value: number) => (value === 0 ? 'No pujar' : `Pujar ${cards(value)}`),
      sealed: 'Tu puja está cerrada',
    },

    prompt: {
      bid: {
        own: 'Puja para guiar la caravana',
        waiting: 'Ya pujaste. Faltan los demás',
        other: (names: string[]) =>
          `${plural(names.length, { one: 'Falta la puja de', other: 'Faltan las pujas de' })} ${listAnd(names)}`,
      },
      march: {
        own: (left: number) => `Guía la caravana: hasta ${steps(left)} más`,
        camp: 'Acampar aquí',
        other: (name: string) => `${name} guía la caravana`,
      },
      gift: {
        own: (left: number) =>
          left === 1 ? 'Elige una carta de regalo' : `Elige una carta: te quedan ${gifts(left)}`,
        take: (resource: ResourceCode) => `Tomar ${good(resource)}`,
        other: (names: string[]) =>
          `${listAnd(names)} ${plural(names.length, { one: 'elige un regalo', other: 'eligen regalos' })}`,
      },
      settlers: {
        own: 'Dados iguales: haz crecer a los colonos libres',
        other: (name: string) => `${name} hace crecer a los colonos libres`,
      },
    },

    chronicle: {
      quiet: { name: 'Día tranquilo', about: 'No pasa nada más.' },
      fair_wind: {
        name: 'Viento a favor',
        about: 'En este turno puedes comerciar con la reserva 3 por 1.',
      },
      soft_rain: {
        name: 'Lluvia mansa',
        about: 'Sembrados y pastos dan una carta más por edificio.',
      },
      deep_vein: { name: 'Veta honda', about: 'Cerros y montañas dan una carta más por edificio.' },
      road_crew: {
        name: 'Cuadrilla real',
        about: 'Quien tiene el turno recibe 1 madera y 1 arcilla.',
      },
      merchantmen: {
        name: 'Barcos mercantes',
        about: 'Cada puerto de una materia prima da 1 carta a quien tiene un edificio ahí.',
      },
      amnesty: { name: 'Amnistía', about: `${capitalize(terms.robber.the)} vuelve al desierto.` },
      open_hand: { name: 'Mano tendida', about: 'Quien va último elige una carta de la reserva.' },
    } satisfies Record<ChronicleCode | 'quiet', { name: string; about: string }>,

    /** `amounts` is a list of cards in words, or the shares of the players in words. */
    event: {
      chronicle_drawn: (name: string, shuffled: boolean) =>
        `${shuffled ? 'Se barajaron las crónicas. ' : ''}Crónica: ${name}.`,
      cards_granted: (shares: { who: Who; amounts: string }[]) =>
        `${capitalize(listAnd(shares.map(({ who, amounts }) => `${did(who, 'recibes', 'recibe')} ${amounts}`)))}.`,
      robber_banished: (who: Who | null) =>
        who
          ? `${did(who, 'Gastaste', 'gastó')} 1 favor y ${terms.robber.the} se fue al desierto.`
          : `${capitalize(terms.robber.the)} volvió al desierto.`,
      gift_taken: (who: Who, resource: ResourceCode, source: 'gift' | 'favours' | 'coins') =>
        `${did(who, 'Tomaste', 'tomó')} ${good(resource)}${{ gift: ' de regalo', favours: ' por 2 favores', coins: ' por 4 monedas' }[source]}.`,
      favours_gained: (who: Who, value: number) =>
        `${did(who, 'Vas', 'va')} por detrás y ${who.me ? 'recibes' : 'recibe'} ${favours(value)}.`,
      settlers_road: 'Los colonos libres tienen una carretera más.',
      settlers_settlement: 'Los colonos libres fundaron un poblado.',
      fair_moved: (shares: Shares) =>
        shares.length > 0
          ? `La feria siguió su camino: ${shared(shares, coins)}.`
          : 'La feria siguió su camino.',
      card_sold: (who: Who, resource: ResourceCode, value: number) =>
        `${did(who, 'Vendiste', 'vendió')} ${good(resource)} por ${coins(value)}.`,
      card_bought: (who: Who, resource: ResourceCode, value: number) =>
        `${did(who, 'Compraste', 'compró')} ${good(resource)} por ${coins(value)}.`,
      charter_bought: (who: Who, value: number) =>
        `${did(who, 'Compraste', 'compró')} una carta de privilegio por ${coins(value)}.`,
      bridge_built: (who: Who) => `${did(who, 'Construiste', 'construyó')} un puente.`,
      mill_built: (who: Who) => `${did(who, 'Construiste', 'construyó')} un molino.`,
      keeper_changed: (who: Who) => `${did(who, 'Eres', 'es')} Guardián de los puentes.`,
      bid_placed: (who: Who) => `${did(who, 'Cerraste', 'cerró')} ${who.me ? 'tu' : 'su'} puja.`,
      bids_opened: (guide: Who | null, value: number) =>
        guide
          ? `${did(guide, 'Ganaste', 'ganó')} la puja con ${cards(value)}.`
          : 'Nadie pujó: la caravana no se mueve.',
      caravan_led: (owner: Who | null) =>
        owner
          ? `La caravana avanzó: ${did(owner, 'recibes', 'recibe')} 1 farol por ${owner.me ? 'tu' : 'su'} carretera.`
          : 'La caravana avanzó.',
      caravan_camped: (shares: Shares) =>
        shares.length > 0
          ? `La caravana acampó: ${shared(shares, lanterns)}.`
          : 'La caravana acampó lejos de todos.',
      raider_landed: (value: number, beacon: Who | null, lost: { who: Who; amounts: string }[]) => {
        if (beacon)
          return `Una barca apagó ${beacon.me ? 'tu fogata' : `la fogata de ${beacon.name}`}.`
        if (value > 0) return `Llegó una barca: ya hay ${raiders(value)} en ese hexágono.`
        return ['Los saqueadores se fueron con el botín.']
          .concat(lost.map(({ who, amounts }) => `${did(who, 'Perdiste', 'perdió')} ${amounts}.`))
          .join(' ')
      },
      rider_recruited: (who: Who) => `${did(who, 'Reclutaste', 'reclutó')} un jinete.`,
      rider_rode: (who: Who) => `${did(who, 'Moviste', 'movió')} un jinete.`,
      raider_driven: (who: Who, resource: ResourceCode | null, lit: boolean) =>
        `${did(who, 'Echaste', 'echó')} a un saqueador${resource ? ` y ${who.me ? 'ganaste' : 'ganó'} ${good(resource)}` : ''}.${lit ? ` Arde ${who.me ? 'tu' : 'su'} fogata.` : ''}`,
      order_loaded: (who: Who, origin: number, destination: number) =>
        `${did(who, 'Cargaste', 'cargó')} ${GOODS[origin]} para ${workshop(destination)}.`,
      wagon_drove: (who: Who) => `${did(who, 'Moviste', 'movió')} ${who.me ? 'tu' : 'su'} carro.`,
      order_delivered: (
        who: Who,
        origin: number,
        destination: number,
        { coins: paid, joined, hosts }: { coins: number; joined: boolean; hosts: Who[] }
      ) =>
        [
          `${did(who, 'Entregaste', 'entregó')} ${GOODS[origin]} en ${workshop(destination)}: ${coins(paid)}${joined ? ` y ${points(1)}` : ''}.`,
          ...(hosts.length > 0
            ? [
                `${capitalize(
                  shared(
                    hosts.map(host => ({ who: host, count: 1 })),
                    coins
                  )
                )}.`,
              ]
            : []),
        ].join(' '),
      wagon_raised: (who: Who, level: number) =>
        `${did(who, 'Mejoraste', 'mejoró')} ${who.me ? 'tu' : 'su'} carro al nivel ${number(level)}.`,
      road_paved: (who: Who) => `${did(who, 'Empedraste', 'empedró')} una carretera.`,
    },

    /** For who does not see the board. */
    board: {
      settlers: 'de los colonos libres',
      river: 'río',
      bridge: 'puente',
      lake: 'lago',
      mill: 'con molino',
      beacon: (name: string) => `fogata de ${name}`,
      caravan: 'Aquí está la caravana',
      fair: 'Aquí está la feria',
      raiders: (value: number) => `con ${raiders(value)}`,
      rider: (name: string) => `jinete de ${name}`,
      paved: 'empedrada',
      wagon: (name: string) => `carro de ${name}`,
      workshop: (id: number) => `Aquí está ${workshop(id)}`,
    },
  }
}
