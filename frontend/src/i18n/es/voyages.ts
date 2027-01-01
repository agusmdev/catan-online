import { capitalize, count, listAnd, listOr, plural } from '../format'
import type { ResourceCode, Terms } from '../terms'
import { did, type Who } from './status'

type Cargo = { type: 'settlers' | 'crew' | 'bloom' } | { type: 'crate'; resource: ResourceCode }
type PeopleCode = 'nerevi' | 'oskani' | 'veluma' | 'tirrun'
type MissionCode = 'charts' | 'trust' | 'dens' | 'cures'
type TerrainCode = 'forest' | 'hills' | 'pasture' | 'fields' | 'mountains'
type Cards = Partial<Record<ResourceCode, number>>
type Content =
  | { type: 'sea' | 'fog' | 'fair' | 'uncharted' | 'desert' }
  | {
      type: 'land'
      terrain: TerrainCode
      number: number
    }
  | { type: 'den'; crews: number }
  | { type: 'village'; people: PeopleCode }
  | { type: 'grove'; blooms: number }

const peoples: Record<PeopleCode, string> = {
  nerevi: 'los Nerevi',
  oskani: 'los Oskani',
  veluma: 'los Veluma',
  tirrun: 'los Tirrun',
}

const stepsOf = (has: number, of: number | null) =>
  of === null
    ? `${count(has, { one: 'paso', other: 'pasos' })}, completa`
    : `${has} de ${count(of, { one: 'paso', other: 'pasos' })}`

/** Words that Caravanas has too, each with a sense of its own. */
const favour = { one: 'favor', many: 'favores', a: 'un favor', the: 'el favor' }
const hoard = 'botín'

/** The expansion Voyages: ships, favours and fevers (contracts/voyages.md). */
export const voyages = (terms: Terms) => {
  const cargo = (one: Cargo) =>
    one.type === 'crate' ? `${terms.crate.a} de ${terms[one.resource].one}` : loads[one.type]
  const loads = {
    settlers: terms.settlers.many,
    crew: terms.crew.a,
    bloom: terms.bloom.a,
  }
  /** "2 tripulaciones y un fardo de lana": what is there twice is counted. */
  const loadsOf = (all: Cargo[]) =>
    listAnd(
      [...new Map(all.map(one => [cargo(one), one])).entries()].map(([name, one]) => {
        const amount = all.filter(other => cargo(other) === name).length
        if (amount === 1 || one.type === 'settlers') return name
        return one.type === 'crate'
          ? `${terms.crate.count(amount)} de ${terms[one.resource].one}`
          : terms[one.type].count(amount)
      })
    )
  /** "2 de lana y 1 de mineral", or nothing for no cards. */
  const cards = (some: Cards) =>
    (Object.keys(some) as ResourceCode[]).flatMap(resource =>
      some[resource] ? `${some[resource]} de ${terms[resource].one}` : []
    )
  const content = (one: Content) => {
    if (one.type === 'land') return terms[one.terrain].one
    if (one.type === 'den') return terms.den.one
    if (one.type === 'village') return `${terms.village.one} de ${peoples[one.people]}`
    if (one.type === 'grove') return terms.grove.one
    return 'mar'
  }
  const missions: Record<MissionCode, { name: string; about: string }> = {
    charts: {
      name: 'El gran mapa',
      about: 'Da un paso por cada hexágono sin explorar que descubras.',
    },
    trust: {
      name: 'Manos amigas',
      about: `Lleva a ${terms.village.a} ${terms.crate.the} que pide. Vale 1 punto por cada pueblo distinto, y ese pueblo te debe ${favour.a}, que sirve desde tu próximo turno.`,
    },
    dens: {
      name: 'Costas en disputa',
      about: `Vale 1 punto cada ${terms.den.one} que tengas en tu poder. Lo asaltas con más ${terms.crew.many} a bordo que su guarnición, y otro jugador puede quitártelo.`,
    },
    cures: {
      name: `Contra ${terms.fever.the}`,
      about: `Recoge ${terms.bloom.many} en ${terms.grove.a} y cura con ellas los hexágonos con ${terms.fever.one}. Cada cura da un paso por cada jugador que tiene algo construido ahí, o uno si no hay nadie.`,
    },
  }

  return {
    name: 'Aguas sin nombre',
    about: `Explora en ${terms.voyager.one} un mar que nadie ha dibujado, gánate ${favour.many} y defiende costas lejanas.`,
    scenario: 'Escenario',
    scenarios: {
      first_light: {
        name: 'Primera luz',
        about: 'Una isla rodeada de humo: hay cuatro pueblos ahí fuera. Buena para empezar.',
      },
      moon_gardens: {
        name: terms.grove.titleMany,
        about: `${capitalize(terms.fever.a)} recorre dos islas, y solo la cura una flor que se abre de noche.`,
      },
      four_hearths: {
        name: 'Cuatro hogares',
        about: 'Cuatro pueblos viven en los confines del mar, entre costas que cambian de manos.',
      },
      watchfires: {
        name: 'Costas en vela',
        about: 'Un canal parte la tierra en dos. Arden hogueras en las dos orillas toda la noche.',
      },
      whole_horizon: {
        name: 'Todo el horizonte',
        about: 'Tu tierra queda al sur del mapa. Todo lo demás espera al norte, muy lejos.',
      },
    },
    goal: (points: number) => `Gana quien llega a ${points} puntos.`,
    missionsOf: (codes: MissionCode[]) =>
      `${plural(codes.length, { one: 'Misión', other: 'Misiones' })}: ${listAnd(codes.map(code => missions[code].name))}.`,
    missions,
    peoples,
    cargo,
    /** A hex of this expansion, as a screen reader says it. */
    hex: {
      uncharted: 'hexágono sin explorar',
      den: (disc: number, terrain: TerrainCode, crews: number, isHeld: boolean) =>
        `${terms.den.one} ${disc} de ${terms[terrain].one}, ${isHeld ? 'tomado' : 'sin dueño'}, con ${terms.crew.count(crews)}`,
      village: (people: PeopleCode, wants: ResourceCode) =>
        `${terms.village.one} de ${peoples[people]}, que pide ${terms[wants].one}`,
      grove: (blooms: number) => `${terms.grove.one} con ${terms.bloom.count(blooms)}`,
    },
    piece: {
      name: {
        wharf: terms.wharf.title,
        ship: terms.voyager.title,
        settlers: terms.settlers.title,
        crew: terms.crew.title,
        nerevi: 'Corrientes de los Nerevi',
        tirrun: 'Torres de los Tirrun',
      },
      /** The price of what a people does for the player. */
      favour: `1 ${favour.one}`,
      needs: {
        wharf: `Necesitas ${terms.settlement.a} en la costa.`,
        ship: `Necesitas ${terms.wharf.a} con mar libre al lado.`,
        berth: `Cada ${terms.voyager.one} necesita ${terms.wharf.a} propio.`,
        load: `Necesitas ${terms.voyager.a} con espacio junto a algo que hayas construido.`,
        free: `Hay ${terms.raider.a} sobre tu ${terms.voyager.one}: ahí no se puede cargar.`,
        nerevi: `Úsalo cuando un ${terms.voyager.one} ya haya navegado en este turno.`,
        tirrun: 'Ya no queda nada sin explorar.',
        fresh: 'Podrás usarlo desde tu próximo turno.',
        crate: (cards: number) => `Necesitas ${cards} cartas iguales.`,
      },
      anyCrate: terms.crate.title,
      crateCost: (cards: number) => `${cards} cartas iguales`,
      /** Which of several, for who does not see it. */
      shipNamed: (number: number, loads: Cargo[]) =>
        `${terms.voyager.title} ${number}, ${loads.length === 0 ? 'sin carga' : `con ${loadsOf(loads)}`}`,
      raiderNamed: (number: number) => `${terms.raider.title} ${number}`,
      crateOf: (resource: ResourceCode) => `${terms.crate.title} de ${terms[resource].one}`,
      wharf: {
        ask: `Elige qué ${terms.settlement.one} será ${terms.wharf.one}`,
        trial: `¿${terms.wharf.title} aquí?`,
        confirm: 'Construir',
      },
      firstWharf: {
        ask: `Coloca tu ${terms.wharf.one} en la costa`,
        trial: `¿${terms.wharf.title} aquí?`,
        confirm: 'Colocar',
      },
      ship: {
        ask: `Elige dónde va tu ${terms.voyager.one}`,
        trial: `¿${terms.voyager.title} aquí?`,
        confirm: 'Botar',
      },
      load: (goods: string) => ({
        ask: `${goods}: elige ${terms.voyager.a}`,
        trial: `¿Cargar en este ${terms.voyager.one}?`,
        confirm: 'Cargar',
      }),
      fleet: {
        ask: `Elige ${terms.voyager.a} para moverlo`,
        trial: '¿Navegar?',
        confirm: 'Navegar',
      },
      /** The road of the first round goes to the wharf, and the settlement brings the cards of both. */
      firstRoad: `Coloca ${terms.road.a} junto a tu ${terms.wharf.one}`,
      home: {
        ask: `Coloca tu ${terms.settlement.one}. Recibes 1 carta por cada terreno que tocan él y tu ${terms.wharf.one}`,
        trial: `¿${terms.settlement.title} aquí?`,
        confirm: 'Colocar',
      },
      landing: {
        ask: `Elige dónde fundan tus ${terms.settlers.many}`,
        trial: `¿Fundar ${terms.settlement.a} aquí?`,
        confirm: 'Fundar',
      },
      /** Several ships could found there. */
      founder: {
        ask: `Elige de qué ${terms.voyager.one} bajan tus ${terms.settlers.many}`,
        trial: `¿Fundar con este ${terms.voyager.one}?`,
        confirm: 'Fundar',
      },
      raiderOrHiding: {
        ask: `Elige ${terms.raider.a}, o dónde aparece el que está escondido`,
        trial: `¿${terms.raider.title} aquí?`,
        confirm: 'Mover',
      },
      fever: {
        ask: `Elige a qué costa llega ${terms.fever.the}`,
        trial: `¿${terms.fever.title} aquí?`,
        confirm: 'Elegir',
      },
      trouble: {
        ask: `Elige en el mar para ${terms.raider.the}, o una costa para ${terms.fever.the}`,
        trial: '¿Aquí?',
        confirm: 'Elegir',
      },
      nerevi: {
        ask: `Elige qué ${terms.voyager.one} vuelve a navegar`,
        trial: `¿Este ${terms.voyager.one}?`,
        confirm: `Usar ${favour.one}`,
      },
      tirrun: {
        ask: 'Elige qué hexágono descubren los Tirrun',
        trial: '¿Descubrir este?',
        confirm: 'Descubrir',
      },
      sail: { ask: 'Elige hasta dónde navega', trial: '¿Navegar hasta aquí?', confirm: 'Navegar' },
      scout: { ask: 'Elige qué hexágono explora', trial: '¿Explorar este?', confirm: 'Explorar' },
      scouts: {
        ask: `Elige qué ${terms.voyager.one} explora`,
        trial: '¿Explorar este?',
        confirm: 'Explorar',
      },
      raider: {
        ask: `Elige a dónde va ${terms.raider.the}`,
        trial: `¿${terms.raider.title} aquí?`,
        confirm: 'Mover',
      },
      anyRaider: {
        ask: `Elige qué ${terms.raider.one} mueves`,
        trial: `¿${terms.raider.title} aquí?`,
        confirm: 'Mover',
      },
    },
    prompt: {
      setup_settlement: {
        own: `Coloca tu ${terms.wharf.one} en la costa`,
        other: (name: string) => `${name} coloca su ${terms.wharf.one}`,
      },
      setup_road: {
        own: `Coloca tu primer ${terms.voyager.one} donde quieras del mar conocido`,
        other: (name: string) => `${name} coloca su primer ${terms.voyager.one}`,
      },
      first_road: {
        own: `Coloca ${terms.road.a} junto a tu ${terms.wharf.one}`,
        other: (name: string) => `${name} coloca ${terms.road.a}`,
      },
      home: {
        own: `Coloca tu ${terms.settlement.one}`,
        other: (name: string) => `${name} coloca su ${terms.settlement.one}`,
      },
      raider: {
        own: `Salió un 7: mueve ${terms.raider.a}`,
        other: (name: string) => `${name} mueve ${terms.raider.a}`,
      },
      fever: {
        own: `Salió un 7: elige a dónde llega ${terms.fever.the}`,
        other: (name: string) => `${name} elige a dónde llega ${terms.fever.the}`,
      },
      trouble: {
        own: `Salió un 7: mueve ${terms.raider.a} o lleva ${terms.fever.the} a una costa`,
        other: (name: string) => `${name} elige entre ${terms.raider.the} y ${terms.fever.the}`,
      },
      raid: {
        own: (names: string[]) => `Elige a quién roba ${terms.raider.the}: ${listOr(names)}`,
        other: (name: string) => `${name} elige a quién roba ${terms.raider.the}`,
      },
    },
    act: {
      sail: 'Navegar',
      scout: 'Explorar',
      found: 'Fundar',
      storm: 'Asaltar',
      land_crew: 'Reforzar',
      give_crate: `Entregar ${terms.crate.one}`,
      pick_bloom: 'Recoger flor',
      cure: 'Curar',
      chase: `Expulsar ${terms.raider.toThe}`,
      chaseNumber: (raider: number) => `Expulsar ${terms.raider.toThe} ${raider}`,
      /** "Asaltar: escondite 8", when there are two to choose from. */
      of: (action: string, place: string) => `${action}: ${place}`,
      /** "Navío 2: Recoger flor", when several ships can act. */
      byShip: (ship: number, action: string) => `${terms.voyager.title} ${ship}: ${action}`,
      /** "Recoger flor al este", when a ship has two groves beside it. `null`: where it is. */
      at: (action: string, towards: string | null) => `${action} ${towards ?? 'aquí'}`,
      throwAway: 'Tirar carga',
      keep: 'No tirar nada',
      overboard: (ship: number, what: Cargo) =>
        `${terms.voyager.title} ${ship}: tirar ${cargo(what)}`,
      raid: (name: string, cards: number) =>
        `Que robe a ${name}, que tiene ${count(cards, { one: 'carta', other: 'cartas' })}`,
    },
    /** What the pictures of ships and raiders show. Takes names of hexes. */
    board: {
      ship: (colour: string, number: number, place: string, loads: Cargo[]) =>
        `${terms.voyager.title} ${number} ${colour}: ${place}. ${loads.length === 0 ? 'Bodega vacía' : `Lleva ${loadsOf(loads)}`}`,
      /** Who holds a den, and with how much. */
      garrison: (den: string, colour: string, crews: number) =>
        `${capitalize(den)}: lo defiende el jugador ${colour} con ${terms.crew.count(crews)}`,
      fever: (place: string) => `${terms.fever.title} en ${place}: no produce nada`,
      raider: (place: string | null, taken: Cards) => {
        const held = cards(taken)
        const where = place ?? 'escondido'
        return `${terms.raider.title}: ${where}. ${held.length === 0 ? `Sin ${hoard}` : `${capitalize(hoard)}: ${listAnd(held)}`}`
      },
    },
    guide: {
      missions: 'Misiones',
      /** "3 de 6 pasos". `of` is null when a mission of steps gives no more points. */
      progress: {
        charts: (has: number, of: number | null) => stepsOf(has, of),
        cures: (has: number, of: number | null) => stepsOf(has, of),
        trust: (has: number, of: number | null) => `${has} de ${of ?? has} pueblos`,
        dens: (has: number, of: number | null) =>
          `${has} de ${terms.den.count(of ?? has)} a la vista`,
      } satisfies Record<MissionCode, (has: number, of: number | null) => string>,
      milestones: (steps: number[]) => `Da un punto a los ${listAnd(steps.map(String))} pasos.`,
      raiders: terms.raider.titleMany,
      hidden: 'Escondido',
      hoard: (taken: Cards) => {
        const held = cards(taken)
        return held.length === 0 ? `Sin ${hoard}` : `${capitalize(hoard)}: ${listAnd(held)}`
      },
      /** The favours that a player may use, for their plate. */
      owed: (all: PeopleCode[]) =>
        all.length === 0
          ? `Sin ${favour.many}`
          : `${capitalize(favour.many)} de ${listAnd(all.map(one => peoples[one]))}`,
      fleet: 'Tu flota',
      ship: (number: number) => `${terms.voyager.title} ${number}`,
      noShips: `Todavía no tienes ${terms.voyager.many}.`,
      hold: (loads: Cargo[]) => (loads.length === 0 ? 'Bodega vacía' : `Lleva ${loadsOf(loads)}`),
      range: (left: number) => (left === 0 ? 'No llega más lejos' : `Le quedan ${left}`),
      favours: {
        nerevi: `Los Nerevi leen las corrientes: un ${terms.voyager.one} tuyo navega como si empezara el turno.`,
        oskani: `Los Oskani comercian en todas las costas: suben ${terms.crate.a} a tu ${terms.voyager.one}, esté donde esté.`,
        veluma: 'Los Veluma comparten su cosecha: 2 cartas iguales, las que elijas.',
        tirrun: 'Los Tirrun ven muy lejos: descubres el hexágono que elijas.',
      } satisfies Record<PeopleCode, string>,
      rules: 'Cómo se juega',
      list: ({
        hasRaiders,
        hasFevers,
        hasCrews,
      }: {
        hasRaiders: boolean
        hasFevers: boolean
        hasCrews: boolean
      }) => [
        `En tu turno construyes, comercias, cargas y navegas en el orden que quieras.`,
        `Un ${terms.voyager.one} vacío avanza 6. Cada hueco ocupado de su bodega, que tiene 3, le quita 1.`,
        `Junto a un hexágono sin explorar, un ${terms.voyager.one} puede descubrirlo: le cuesta 4 de alcance, así que conviene ir con poca carga.`,
        `Cargas junto a lo que hayas construido. ${capitalize(terms.settlers.the)} ocupan 2 huecos y fundan ${terms.settlement.a} sin ${terms.road.many}. Todo lo demás ocupa 1.`,
        `${terms.wharf.title}: vale 1 punto, igual que ${terms.settlement.a}. Te permite tener otro ${terms.voyager.one} y mejora tu cambio con ${terms.supply.the}: 4 por 1 con uno, 3 por 1 con dos y 2 por 1 con tres.`,
        ...(hasCrews
          ? [
              `Las ${terms.crew.many} toman y defienden ${terms.den.many}${hasRaiders ? `, y expulsan ${terms.raider.toThe}` : ''}.`,
            ]
          : []),
        ...(hasRaiders
          ? [
              `Con un 7, ${terms.raider.the} va donde diga quien tiró: cierra el paso y se guarda una carta. Al llegar a 8 las entierra, vuelven a ${terms.supply.the} y se esconde. Con ${terms.crew.a} al lado lo expulsas y te quedas todo su ${hoard}.`,
            ]
          : []),
        ...(hasFevers
          ? [
              `Con un 7 ${hasRaiders ? 'también puede llegar' : 'llega'} ${terms.fever.the} a una costa, que deja de producir hasta que alguien la cura. Cada 7 abre además ${terms.bloom.a} en cada ${terms.grove.one}.`,
            ]
          : []),
        `No hay ${terms.city.many} ni ${terms.development.many}. ${capitalize(terms.longest_road.the)} vale 2 puntos.`,
      ],
    },
    shop: {
      price: `1 ${favour.one}`,
      notNow: 'Podrás usarlo desde tu próximo turno, después de tirar los dados.',
      soon: 'Podrás usarlo en tu turno, en cuanto puedas construir.',
      noRoom: `Necesitas ${terms.voyager.a} con espacio.`,
      empty: (resources: ResourceCode[]) =>
        `En ${terms.supply.the} no queda ${listOr(resources.map(resource => terms[resource].one))}.`,
      oskani: {
        title: 'Barcas de los Oskani',
        about: `Suben ${terms.crate.a} a tu ${terms.voyager.one}, esté donde esté.`,
        take: (resource: ResourceCode, ship: number) =>
          `${terms.crate.title} de ${terms[resource].one} al ${terms.voyager.one} ${ship}`,
      },
      veluma: {
        title: 'Cosecha de los Veluma',
        about: 'Dos cartas iguales a elección.',
        take: (resource: ResourceCode) => `Tomar 2 de ${terms[resource].one}`,
      },
    },
    event: {
      wharf_built: (who: Who) => `${did(who, 'Construiste', 'construyó')} ${terms.wharf.a}.`,
      ship_built: (who: Who) => `${did(who, 'Botaste', 'botó')} ${terms.voyager.a}.`,
      loaded: (who: Who, what: Cargo) => `${did(who, 'Cargaste', 'cargó')} ${cargo(what)}.`,
      thrown_away: (who: Who, what: Cargo) =>
        `${did(who, 'Tiraste', 'tiró')} ${cargo(what)} por la borda.`,
      sailed: (who: Who) => `${did(who, 'Navegaste', 'navegó')}.`,
      hex_charted: (who: Who, found: Content) =>
        `${did(who, 'Descubriste', 'descubrió')} ${content(found)}.`,
      founded: (who: Who) =>
        `${did(who, 'Fundaste', 'fundó')} ${terms.settlement.a} con ${terms.settlers.many}.`,
      den_stormed: (who: Who, loser: Who | null, crews: number) =>
        `${did(who, 'Tomaste', 'tomó')} ${terms.den.a}${loser === null ? '' : loser.me ? ' tuyo' : ` de ${loser.name}`} y ${who.me ? 'dejaste' : 'dejó'} ${terms.crew.count(crews)}.`,
      crew_landed: (who: Who) => `${did(who, 'Reforzaste', 'reforzó')} ${terms.den.a}.`,
      crate_given: (who: Who, people: PeopleCode, wants: ResourceCode) =>
        `${did(who, 'Llevaste', 'llevó')} ${terms.crate.a} a ${peoples[people]}, que ${who.me ? 'te deben' : 'le deben'} ${favour.a} y ahora piden ${terms[wants].one}.`,
      favour_used: (who: Who, people: PeopleCode, some: Cards) => {
        const got = cards(some)
        return `${did(who, 'Usaste', 'usó')} ${favour.the} de ${peoples[people]}${got.length === 0 ? '' : `: ${listAnd(got)}`}.`
      },
      bloom_picked: (who: Who) => `${did(who, 'Recogiste', 'recogió')} ${terms.bloom.a}.`,
      blooms_opened: (groves: number) =>
        `Se abrió ${terms.bloom.a} en ${plural(groves, { one: terms.grove.a, other: `${groves} ${terms.grove.many}` })}.`,
      cured: (who: Who, steps: number) =>
        `${did(who, 'Curaste', 'curó')} una costa: ${count(steps, { one: 'paso', other: 'pasos' })}.`,
      raider_moved: (who: Who) => `${did(who, 'Moviste', 'movió')} ${terms.raider.the}.`,
      raider_robbed: (who: Who, resource: ResourceCode) =>
        who.me
          ? `${capitalize(terms.raider.the)} te quitó ${terms[resource].one}.`
          : `${capitalize(terms.raider.the)} le quitó ${terms[resource].one} a ${who.name}.`,
      hoard_buried: (taken: Cards) =>
        `${capitalize(terms.raider.the)} enterró su ${hoard} y se escondió. Vuelven a ${terms.supply.the}: ${listAnd(cards(taken))}.`,
      raider_chased: (who: Who, taken: Cards) => {
        const got = cards(taken)
        return `${did(who, 'Expulsaste', 'expulsó')} ${terms.raider.toThe}${got.length === 0 ? '' : ` y ${who.me ? 'te quedaste' : 'se quedó'} con su ${hoard}: ${listAnd(got)}`}.`
      },
      fever_came: (who: Who, hasEnded: boolean) =>
        `${did(who, 'Llevaste', 'llevó')} ${terms.fever.the} a una costa${hasEnded ? ', y terminó la más antigua' : ''}.`,
    },
  }
}
