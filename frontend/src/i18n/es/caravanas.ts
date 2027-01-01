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
  | 'pilgrims'
  | 'deep_vein'
  | 'merchantmen'
  | 'open_hand'
/** What each player received: coins or lanterns. */
type Shares = { who: Who; count: number }[]

const coins = (value: number) => count(value, { one: 'moneda', other: 'monedas' })
const lanterns = (value: number) => count(value, { one: 'farol', other: 'faroles' })
const beacons = (value: number) => count(value, { one: 'fogata', other: 'fogatas' })
const favours = (value: number) => count(value, { one: 'favor', other: 'favores' })
const bundles = (value: number) => count(value, { one: 'bulto', other: 'bultos' })
const cards = (value: number) => count(value, { one: 'carta', other: 'cartas' })
const steps = (value: number) => count(value, { one: 'paso', other: 'pasos' })
const points = (value: number) => count(value, { one: 'punto', other: 'puntos' })
const gifts = (value: number) => count(value, { one: 'regalo', other: 'regalos' })

/** "Ana recibe 2 monedas y tú recibes 1 moneda" */
const shared = (shares: Shares, thing: (value: number) => string) =>
  listAnd(shares.map(({ who, count: value }) => `${did(who, 'recibes', 'recibe')} ${thing(value)}`))

/** Our wandering fair. The word `fair` of the terms is another thing: a hex of Mareas. */
const FAIR = 'la feria'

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
/** "a la alfarería", "al telar" */
const toWorkshop = (id: number) => `a ${workshop(id)}`.replace(/^a el /, 'al ')
/** "de la alfarería", "del telar" */
const ofWorkshop = (id: number) => `de ${workshop(id)}`.replace(/^de el /, 'del ')
/** Without its article, for a sign: "Alfarería" */
const signOf = (id: number) => capitalize(workshop(id).replace(/^(el|la) /, ''))

/** The expansion Caravanas y Fronteras: contracts/caravanas.md. */
export const caravanas = (terms: Terms) => {
  const good = (resource: ResourceCode) => terms[resource].one
  return {
    name: 'Caravanas y Fronteras',
    about:
      'Escenarios de comercio, viajes y luces en la costa, y pequeñas variantes para la partida de siempre.',
    scenario: 'Escenario',
    variant: 'Variantes',
    /** With the variants of the room. */
    goal: (value: number) => `Gana quien tiene ${points(value)} en su turno.`,
    /** The scenario and its variants, for who cannot change them. */
    summary: (scenario: string, variants: string[]) =>
      variants.length === 0 ? scenario : `${scenario}, con ${listAnd(variants)}`,
    needsVariant: 'Este escenario necesita al menos una variante.',
    scenarios: {
      open_road: {
        name: 'Rumbo abierto',
        about: 'La isla de siempre, con las variantes que elijas.',
        help: ['Se juega como siempre. Las variantes que elegiste cambian los detalles.'],
        start: 'Lee abajo qué cambia cada variante. Lo demás ya lo conoces.',
      },
      duel: {
        name: 'Duelo de sendas',
        about:
          'Para dos: colonos libres crecen entre ustedes, y quien va por detrás recibe favores.',
        help: [
          `Los colonos libres no son de nadie, pero ocupan lugar. Si ${terms.road.a} ${terms.road.agree('tuy')} llega a un ${terms.settlement.one} suyo, comercias 3 por 1.`,
          'Con dados iguales, quien tiene el turno coloca una pieza de los colonos.',
          'Desde el tercer turno, si empiezas con menos puntos que tu rival recibes 1 favor, o 2 si te lleva 3 o más. Puedes guardar 5.',
          `Con 1 favor haces crecer a los colonos cuando quieras. Con 2 tomas una carta ${terms.supply.ofThe}.`,
        ],
        start:
          'Mira dónde están los colonos: una ruta hasta ellos te abre el comercio 3 por 1, y puedes hacerlos crecer para cerrarle el paso a tu rival. Si vas por detrás, usa tus favores.',
      },
      fair: {
        name: `${capitalize(FAIR)} errante`,
        about: `Compra y vende con monedas. Los precios cambian con cada trato y ${FAIR} no se queda quieta.`,
        help: [
          'Vende una carta a su precio, o cómprala por una moneda más. Cada venta baja el precio y cada compra lo sube.',
          `Cada vez que te toca puedes hacer 3 tratos, o 5 si tienes un edificio en ${FAIR}.`,
          `En cada ronda ${FAIR} pasa al siguiente hexágono de su recorrido, marcado en el tablero: ahí cada ${terms.settlement.one} gana 2 monedas y cada ${terms.city.one}, 4.`,
          'Una carta de privilegio vale 1 punto. La primera cuesta 14 monedas, la segunda 18 y la tercera 22.',
        ],
        start: `Construye junto al recorrido de ${FAIR}. Vende lo que te sobra cuando está caro y junta monedas para un privilegio.`,
      },
      river_mills: {
        name: 'Molinos del río',
        about:
          'Cruza el río con puentes y levanta molinos en la orilla: la crecida los hace trabajar.',
        help: [
          `Por el río solo pasan puentes. Un puente cuesta ${terms.wood.count(1)}, ${terms.brick.count(1)} y ${terms.ore.count(1)}, y cuenta como ${terms.road.one}.`,
          `Un molino va junto a un edificio tuyo en la orilla. Cuesta ${terms.wood.count(2)}, ${terms.wheat.count(1)} y ${terms.ore.count(1)}, vale 1 punto y te deja comerciar 3 por 1. Tienes 2.`,
          'Con dados iguales el río crece: cada molino te da 1 carta a elección.',
          'Quien junta 2 puentes es Guardián de los puentes y gana 2 puntos, hasta que alguien tenga más.',
        ],
        start: `Pon tu primer ${terms.settlement.one} en la orilla: ahí puedes levantar un molino y tender los puentes.`,
      },
      lanterns: {
        name: 'Vendedores de faroles',
        about:
          'Una caravana vende faroles de pueblo en pueblo. Puja en secreto para guiarla y quédate con las ventas.',
        help: [
          'Desde la segunda ronda, antes de tirar todos pujan a la vez con 0 a 5 cartas. Solo paga quien gana.',
          'Con igual número de cartas gana quien tiene menos puntos a la vista. Si siguen iguales, gana quien viene primero en la ronda después de quien guio la última vez; en la primera puja, desde quien abrió la partida.',
          'Quien gana guía la caravana, un paso por cada carta que pujó como máximo.',
          `Cuando la caravana llega a un edificio de otra persona, quien guía gana faroles: 1 por ${terms.settlement.a} y 2 por ${terms.city.a}. Tus edificios no compran.`,
          'Donde la caravana acampa, los hexágonos vecinos dan una carta más por edificio.',
          'Cada 3 faroles valen 1 punto. Con 5 o 6 jugadores, cada 2.',
        ],
        start:
          'Puja cuando la caravana esté a pocos pasos de los edificios de tus rivales. Si no te alcanza, deja que paguen los demás.',
      },
      coast_fires: {
        name: 'Fuegos en la costa',
        about:
          'De noche los barcos mercantes buscan una luz. Guíalos con tus fogatas y corre por la carga de los que encallan.',
        help: [
          'Con 4 o menos, o con 10 o más, un barco se acerca a un hexágono de la costa.',
          'Si ahí arde una fogata, llega a salvo: quien la encendió toma 2 cartas de esa tierra y la fogata se apaga.',
          'Si está a oscuras, encalla y deja un bulto en la playa. Caben 2 en cada hexágono.',
          `Un jinete cuesta ${terms.wool.count(1)} y ${terms.wheat.count(1)}. Tienes 3. En cada turno cada uno cabalga 2 tramos a campo abierto, o 4 si en todos hay ${terms.road.one}.`,
          `Al llegar junto a un hexágono con carga, el jinete recoge un bulto y tomas una carta de esa tierra, si queda en ${terms.supply.the}.`,
          'Quien recoge el último bulto de un hexágono enciende ahí su fogata: vale 1 punto mientras arde.',
        ],
        start: `Recluta pronto un jinete en ${terms.settlement.a} de la costa. Tus ${terms.road.many} lo llevan más lejos.`,
      },
      workshops: {
        name: 'La ronda de los talleres',
        about: `Tu carro lleva encargos y empiedra tus ${terms.road.many}. Llega empedrando a cada taller.`,
        help: [
          `Unes un taller cuando lo toca ${terms.road.a} ${terms.road.agree('tuy')} ${terms.road.agree('empedrad')}: vale 1 punto, aunque otros también lo unan. Si los unes todos cierras la ronda y ganas 2 más.`,
          `Tu carro empiedra: donde esté parado, paga 4 monedas por ${terms.road.a} ${terms.road.agree('tuy')} que toque esa ${terms.corner.one}.`,
          'Las monedas salen de los encargos. Carga uno en el taller donde empieza y llévalo a su destino para cobrar. Caben 2.',
          `En cada turno tu carro tiene fuerza 8. Un paso cuesta 3 a campo abierto, 2 por ${terms.road.a} y 1 si está ${terms.road.agree('empedrad')}.`,
          `Al entregar, cada rival con ${terms.road.many} por donde pasaste cobra 1 moneda.`,
          'Con 6 monedas compras una carta.',
        ],
        start: `Todos los carros salen de ${workshop(0)}. Construye ${terms.road.many} que lleguen a los talleres, y busca encargos que terminen donde quieres empedrar.`,
      },
    } satisfies Record<Scenario, { name: string; about: string; help: string[]; start: string }>,
    variants: {
      chronicles: {
        name: 'Crónicas del viaje',
        about:
          'Un mazo de 36 cartas reemplaza los dados. Si un número se repite antes del próximo 7, ocurre el suceso que marca la rueda. Con un 7 se baraja todo y se empieza de nuevo.',
      },
      truce: {
        name: 'Tregua con el último',
        about: `A quien tiene menos puntos a la vista, también si empata en eso, no le roban ni le hacen descartar con un 7. El hexágono ${terms.robber.ofThe} todavía le da 1 carta por edificio.`,
      },
      harbour_guild: {
        name: `Gremio de ${terms.port.many}`,
        about: `Tener ${terms.port.many} 2 por 1 de dos recursos distintos vale 1 punto, y de cuatro o más valen 2. Se gana con 1 punto más.`,
      },
    },

    /** The panel of the scenario beside the board. */
    panel: {
      title: 'Escenario',
      help: 'Cómo se juega',
      start: 'Para empezar:',
      /** The strip of a phone, which opens the rest. */
      open: (name: string) => `${name}: ver el escenario y sus reglas`,
      players: 'Cómo va cada uno',
      prices: 'Precios de hoy',
      noMoreCharters: 'Ya tienes las 3 cartas de privilegio',
      caravanGuide: (name: string) => `La última vez guio ${name}`,
      noGuide: 'La caravana todavía no tuvo guía',
      bids: 'La puja',
      bidPlaced: 'Ya pujó',
      bidMissing: 'Falta su puja',
      lastBid: 'La última puja',
      bidCount: (value: number) => (value === 0 ? 'No pujó' : cards(value)),
      paid: (name: string, amounts: string) => `${name} pagó ${amounts}`,
      wrecks: (value: number) =>
        value === 0
          ? 'No hay carga en la playa'
          : `Hay carga en ${count(value, { one: 'hexágono', other: 'hexágonos' })} de la costa`,
      ridersLeft: (value: number) =>
        value === 0
          ? 'Ya reclutaste a tus 3 jinetes'
          : `Puedes reclutar ${count(value, { one: 'jinete más', other: 'jinetes más' })}`,
      settlers: (roads: number, settlements: number) =>
        `Colonos libres: ${terms.settlement.count(settlements)} y ${terms.road.count(roads)}`,
      noKeeper: 'Nadie es Guardián de los puentes todavía: hacen falta 2 puentes',
      keeperIs: (name: string) => `Guardián de los puentes: ${name}`,
      happening: (name: string) => `Ahora: ${name}`,
      chapterHint: 'Si uno de estos números se repite, gira la rueda.',
      nextTitle: 'Próximo suceso',
      nextShort: (name: string) => `Próximo: ${name}`,
      nextFair: (place: string) => `Próxima ronda: ${place}`,
      variantsOn: 'También se juega con',
      wheel: 'Los sucesos, en el orden de la rueda',
      coins,
      lanterns,
      beacons,
      favours,
      ofLanterns: (have: number, each: number) =>
        `${number(have % each)} de ${number(each)} para 1 punto`,
      charters: (value: number) =>
        count(value, { one: 'carta de privilegio', other: 'cartas de privilegio' }),
      joined: (value: number) => count(value, { one: 'taller unido', other: 'talleres unidos' }),
      ofWorkshops: (have: number, all: number) => `${number(have)} de ${number(all)} talleres`,
      round: 'Cerró la ronda',
      mills: (value: number) => count(value, { one: 'molino', other: 'molinos' }),
      bridges: (value: number) => count(value, { one: 'puente', other: 'puentes' }),
      riders: (value: number) => count(value, { one: 'jinete', other: 'jinetes' }),
      strength: (value: number) => `Fuerza: ${number(value)}`,
      keeper: 'Guardián de los puentes',
      ports: (value: number) =>
        `${count(value, { one: 'recurso', other: 'recursos' })} con ${terms.port.one} 2 por 1`,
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
        `${capitalize(GOODS[origin])} ${ofWorkshop(origin)} ${toWorkshop(destination)}: ${coins(pay)}`,
      workshop: signOf,
    },

    /** The buttons of the action phase. */
    act: {
      title: 'Caravanas',
      /** The button in the bar, by scenario, and the title of what it opens. */
      open: { fair: 'Feria', workshops: 'Carro', duel: 'Favores' },
      titles: {
        fair: `Tratos en ${FAIR}`,
        workshops: 'Tu carro',
        duel: 'Tus favores',
      },
      sellShort: (price: number) => `Vender +${number(price)}`,
      buyShort: (price: number) => `Comprar −${number(price)}`,
      held: (value: number) => `Tienes ${number(value)}`,
      charterName: 'Carta de privilegio',
      charterAbout: (price: number, have: number) =>
        `Vale 1 punto. Cuesta ${coins(price)} y tienes ${number(have)}.`,
      charterShort: 'Comprar',
      load: 'Cargar',
      cards: (have: number) => `Una carta por 6 monedas (tienes ${number(have)})`,
      favourCards: (have: number) => `Una carta por 2 favores (tienes ${number(have)})`,
      settlersAbout: `Colocas ya una pieza de los colonos libres, ${terms.road.one} o ${terms.settlement.one}.`,
      settlersShort: 'Crecer',
      settlersStuck: 'Ahora los colonos no tienen dónde crecer.',
      notNow: 'Solo en tu turno, después de tirar los dados.',
      missingCoins: (value: number) =>
        `${plural(value, { one: 'Te falta', other: 'Te faltan' })} ${coins(value)}.`,
      missingFavours: (value: number) =>
        `${plural(value, { one: 'Te falta', other: 'Te faltan' })} ${favours(value)}.`,
      wagonFull: 'Tu carro va lleno: entrega un encargo para cargar otro.',
      noOrderHere: 'Lleva el carro a un taller con un encargo abierto para cargarlo.',
      sell: (resource: ResourceCode, price: number) =>
        `Vender ${good(resource)} por ${coins(price)}`,
      buy: (resource: ResourceCode, price: number) =>
        `Comprar ${good(resource)} por ${coins(price)}`,
      charter: (price: number) => `Comprar un privilegio por ${coins(price)}`,
      bridge: 'Puente',
      mill: 'Molino',
      // With the verb of its button before it: "Mover un jinete tuyo".
      recruit: 'Jinete nuevo',
      ride: 'Un jinete tuyo',
      drive: 'El carro',
      loadOrder: (origin: number, destination: number) =>
        `Cargar ${GOODS[origin]} para ${workshop(destination)}`,
      /** The same without the verb, beside the button. */
      orderTo: (destination: number, pay: number) => `Para ${workshop(destination)}: ${coins(pay)}`,
      pave: capitalize(terms.road.a),
      /** Why a piece has no place now. */
      needs: {
        bridge: `Necesitas ${terms.road.a} o un edificio que llegue a la orilla.`,
        mill: 'Necesitas un edificio tuyo en la orilla y sin molino.',
        recruit: 'Necesitas un edificio con un lado sin jinete.',
        ride: 'Tus jinetes ya cabalgaron en este turno.',
        drive: 'A tu carro no le queda fuerza para otro paso.',
        pave: `Lleva el carro hasta ${terms.road.a} ${terms.road.agree('tuy')} sin empedrar.`,
      },
      buyWithCoins: (resource: ResourceCode) => `Comprar ${good(resource)} por 6 monedas`,
      settlers: 'Hacer crecer a los colonos (1 favor)',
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
      pave: `Elige qué ${terms.road.one} empiedras`,
      lead: 'Elige por dónde sigue la caravana',
      leadLeft: (left: number) =>
        `Elige por dónde sigue la caravana: ${plural(left, { one: 'queda', other: 'quedan' })} ${steps(left)}`,
      settlers: 'Elige dónde crecen los colonos',
      trial: {
        bridge: '¿Un puente aquí?',
        mill: '¿Un molino aquí?',
        recruit: '¿El jinete aquí?',
        rideTo: '¿Cabalgar hasta aquí?',
        drive: '¿El carro por aquí?',
        pave: '¿Empedrar aquí?',
        lead: '¿La caravana por aquí?',
        settlers: '¿Los colonos aquí?',
      },
      confirm: {
        build: 'Construir',
        recruit: 'Reclutar',
        ride: 'Mover',
        drive: 'Mover',
        pave: 'Empedrar',
        lead: 'Avanzar',
        settlers: 'Colocar',
      },
      free: 'Sin costo',
      coins,
      strength: (value: number) => `Fuerza: ${number(value)}`,
    },

    bid: {
      title: 'Puja por la caravana',
      about:
        'Elige de 0 a 5 cartas. Nadie ve tu puja hasta que todos hayan pujado, y solo paga quien gana.',
      pick: 'Hasta 5 cartas',
      open: 'Pujar',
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
        own: 'Haz crecer a los colonos libres',
        other: (name: string) => `${name} hace crecer a los colonos libres`,
      },
    },

    chronicle: {
      quiet: { name: 'Día tranquilo', about: 'No pasa nada más.' },
      fair_wind: {
        name: 'Viento a favor',
        about: `Quien tiene el turno puede comerciar 3 por 1 con ${terms.supply.the}.`,
      },
      soft_rain: {
        name: 'Lluvia mansa',
        about: `${terms.fields.titleMany} y ${terms.pasture.many} dan una carta más por edificio.`,
      },
      deep_vein: {
        name: 'Veta honda',
        about: `${terms.hills.titleMany} y ${terms.mountains.many} dan una carta más por edificio.`,
      },
      road_crew: {
        name: 'Cuadrilla real',
        about: `Quien tiene el turno recibe ${terms.wood.count(1)} y ${terms.brick.count(1)}.`,
      },
      merchantmen: {
        name: 'Barcos mercantes',
        about: `Cada ${terms.port.one} de 2 por 1 da 1 carta a quien tiene un edificio ahí.`,
      },
      pilgrims: {
        name: 'Peregrinos',
        about: `Quien tiene un edificio junto ${terms.robber.toThe} elige una carta ${terms.supply.ofThe}.`,
      },
      open_hand: {
        name: 'Mano tendida',
        about: `Quien va último elige una carta ${terms.supply.ofThe}.`,
      },
    } satisfies Record<ChronicleCode | 'quiet', { name: string; about: string }>,

    /** `amounts` is a list of cards in words, or the shares of the players in words. */
    event: {
      chronicle_drawn: (name: string, shuffled: boolean) =>
        `${shuffled ? 'Se barajaron las crónicas. ' : ''}Crónica: ${name}.`,
      cards_granted: (shares: { who: Who; amounts: string }[]) =>
        `${capitalize(listAnd(shares.map(({ who, amounts }) => `${did(who, 'recibes', 'recibe')} ${amounts}`)))}.`,
      gift_taken: (who: Who, resource: ResourceCode, source: 'gift' | 'favours' | 'coins') =>
        `${did(who, 'Tomaste', 'tomó')} ${good(resource)}${{ gift: ' de regalo', favours: ' por 2 favores', coins: ' por 6 monedas' }[source]}.`,
      favours_gained: (who: Who, value: number) =>
        `${did(who, 'Vas', 'va')} por detrás y ${who.me ? 'recibes' : 'recibe'} ${favours(value)}.`,
      settlers_called: (who: Who) =>
        `${did(who, 'Gastaste', 'gastó')} 1 favor para hacer crecer a los colonos libres.`,
      settlers_road: `Los colonos libres tienen ${terms.road.a} más.`,
      settlers_settlement: `Los colonos libres fundaron ${terms.settlement.a}.`,
      fair_moved: (shares: Shares) =>
        shares.length > 0
          ? `${capitalize(FAIR)} cambió de lugar: ${shared(shares, coins)}.`
          : `${capitalize(FAIR)} cambió de lugar.`,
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
      caravan_led: (guide: Who, sold: number) =>
        sold > 0
          ? `La caravana llegó a un pueblo: ${did(guide, 'vendes', 'vende')} ${lanterns(sold)}.`
          : 'La caravana avanzó.',
      caravan_camped: 'La caravana acampó. Las tierras vecinas dan una carta más por edificio.',
      /** `gain` is what the light brought, in words. */
      ship_came: (wrecked: boolean, keeper: Who | null, gain?: string) => {
        if (keeper) {
          const light = `Un barco llegó guiado por ${keeper.me ? 'tu fogata' : `la fogata de ${keeper.name}`}, que se apagó.`
          return gain ? `${light} ${did(keeper, 'Recibes', 'recibe')} ${gain}.` : light
        }
        return wrecked
          ? 'Un barco encalló a oscuras y dejó un bulto en la playa.'
          : 'Un barco encalló a oscuras y su carga se perdió en el mar.'
      },
      rider_recruited: (who: Who) => `${did(who, 'Reclutaste', 'reclutó')} un jinete.`,
      rider_rode: (who: Who) => `${did(who, 'Moviste', 'movió')} un jinete.`,
      cargo_taken: (who: Who, resource: ResourceCode | null, lit: boolean) =>
        `${did(who, 'Recogiste', 'recogió')} un bulto${resource ? ` y ${who.me ? 'ganaste' : 'ganó'} ${good(resource)}` : ''}.${lit ? ` Arde ${who.me ? 'tu' : 'su'} fogata.` : ''}`,
      order_loaded: (who: Who, origin: number, destination: number) =>
        `${did(who, 'Cargaste', 'cargó')} ${GOODS[origin]} para ${workshop(destination)}.`,
      wagon_drove: (who: Who) => `${did(who, 'Moviste', 'movió')} ${who.me ? 'tu' : 'su'} carro.`,
      order_delivered: (
        who: Who,
        origin: number,
        destination: number,
        { coins: paid, hosts }: { coins: number; hosts: Who[] }
      ) => {
        const delivered = `${did(who, 'Entregaste', 'entregó')} ${GOODS[origin]} en ${workshop(destination)}: ${coins(paid)}.`
        if (hosts.length === 0) return delivered
        const tolls = hosts.map(host => ({ who: host, count: 1 }))
        return `${delivered} ${capitalize(shared(tolls, coins))}.`
      },
      /** `joined` is the number of the workshop that it reached. */
      road_paved: (who: Who, joined: number | null, closed: boolean) =>
        [
          `${did(who, 'Empedraste', 'empedró')} ${terms.road.a}${joined === null ? '' : ` y ${who.me ? 'uniste' : 'unió'} ${workshop(joined)}: ${points(closed ? 3 : 1)}`}.`,
          ...(closed ? ['Con eso se cierra la ronda de los talleres.'] : []),
        ].join(' '),
    },

    /** For who does not see the board. */
    board: {
      title: (name: string) => `${name}, en el tablero`,
      settlersSettlement: (place: string) =>
        `${terms.settlement.title} de los colonos libres. ${place}`,
      settlersRoad: (place: string) => `${terms.road.title} de los colonos libres. ${place}`,
      river: (value: number) => `El río pasa por ${terms.edge.count(value)}:`,
      bridge: (name: string, place: string) => `Puente de color ${name}. ${place}`,
      lakes: (value: number) =>
        value === 1
          ? `El lago ocupa el lugar ${terms.desert.ofThe}`
          : `${number(value)} lagos ocupan el lugar de ${terms.desert.theMany}`,
      mill: (name: string, place: string) => `Molino de color ${name}. ${place}`,
      beacon: (name: string, place: string) => `Arde la fogata de color ${name}: ${place}`,
      caravan: (place: string) => `Aquí está la caravana. ${place}`,
      fair: (place: string) => `${capitalize(FAIR)} está en ${place}`,
      nextFair: (place: string) => `En la próxima ronda ${FAIR} va a ${place}`,
      cargo: (value: number, place: string) => `${capitalize(bundles(value))} de carga en ${place}`,
      rider: (name: string, rode: boolean, place: string) =>
        `Jinete de color ${name}${rode ? ', que ya cabalgó' : ''}. ${place}`,
      paved: (place: string) => `${terms.road.title} ${terms.road.agree('empedrad')}. ${place}`,
      wagon: (name: string, load: string[], place: string) =>
        `Carro de color ${name}, ${load.length > 0 ? `con ${listAnd(load)}` : 'vacío'}. ${place}`,
      goods: (origin: number, destination: number) =>
        `${GOODS[origin]} para ${workshop(destination)}`,
      workshop: (id: number, place: string) => `Aquí está ${workshop(id)}. ${place}`,
    },
  }
}
