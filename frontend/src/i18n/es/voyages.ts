import { capitalize, count, listAnd, listOr, plural } from '../format'
import type { ResourceCode, Terms } from '../terms'
import { did, type Who } from './status'

type Cargo = { type: 'settlers' | 'crew' | 'bloom' } | { type: 'crate'; resource: ResourceCode }
type PeopleCode = 'nerevi' | 'oskani' | 'veluma' | 'tirrun'
type MissionCode = 'charts' | 'dens' | 'blooms' | 'trust'
type Content =
  | { type: 'sea' | 'fog' | 'infirmary' | 'uncharted' | 'desert' }
  | { type: 'fair'; number: number }
  | {
      type: 'land'
      terrain: 'forest' | 'hills' | 'pasture' | 'fields' | 'mountains'
      number: number
    }
  | { type: 'den'; strength: number }
  | { type: 'village'; people: PeopleCode }
  | { type: 'grove'; blooms: number }

const peoples: Record<PeopleCode, string> = {
  nerevi: 'los Nerevi',
  oskani: 'los Oskani',
  veluma: 'los Veluma',
  tirrun: 'los Tirrun',
}

/** Silver has no plural: it is counted in coins. */
const silver = (amount: number) =>
  count(amount, { one: 'moneda de plata', other: 'monedas de plata' })

/** The expansion Voyages: ships, charts and missions (contracts/voyages.md). */
export const voyages = (terms: Terms) => {
  const cargo = (one: Cargo) =>
    one.type === 'crate' ? `${terms.crate.a} de ${terms[one.resource].one}` : loads[one.type]
  const loads = {
    settlers: terms.settlers.many,
    crew: terms.crew.a,
    bloom: terms.bloom.a,
  }
  const content = (one: Content) => {
    if (one.type === 'land') return terms[one.terrain].one
    if (one.type === 'den') return terms.den.one
    if (one.type === 'village') return `${terms.village.one} de ${peoples[one.people]}`
    if (one.type === 'grove') return terms.grove.one
    if (one.type === 'infirmary') return terms.infirmary.one
    return 'mar'
  }
  const missions: Record<MissionCode, { name: string; about: string }> = {
    charts: {
      name: 'El gran mapa',
      about: 'Da un paso por cada hexágono sin explorar que descubras.',
    },
    dens: {
      name: 'Costas libres',
      about: `Lleva ${terms.crew.many} a ${terms.den.a}. Cuando reúnen su fuerza, cae: 2 pasos para quien más llevó y 1 para quien ayudó. Ahuyentar ${terms.raider.a} también da 1.`,
    },
    blooms: {
      name: capitalize(terms.bloom.many),
      about: `Recoge ${terms.bloom.many} en ${terms.grove.a} y llévalas a ${terms.infirmary.the}. Cada una es un paso.`,
    },
    trust: {
      name: 'Manos amigas',
      about: `Lleva a cada ${terms.village.one} ${terms.crate.the} que pide. Cada uno es un paso, y el primero te gana para siempre la amistad de su pueblo.`,
    },
  }

  return {
    name: 'Aguas sin nombre',
    about: `Explora en ${terms.voyager.one} un mar que nadie ha dibujado, funda ${terms.settlement.many} lejos de casa y cumple misiones.`,
    scenario: 'Escenario',
    scenarios: {
      first_light: {
        name: 'Primera luz',
        about: 'La introducción: una isla y, alrededor, un mar por descubrir.',
      },
      watchfires: {
        name: 'Costas en vela',
        about: `Hay hogueras en la otra orilla: libera la costa de ${terms.raider.many}.`,
      },
      moon_gardens: {
        name: terms.grove.titleMany,
        about: 'Una fiebre recorre dos islas, y solo la cura una flor que se abre de noche.',
      },
      four_hearths: {
        name: 'Cuatro hogares',
        about: 'Cuatro pueblos viven en los confines del mar. Gánate su confianza.',
      },
      whole_horizon: {
        name: 'Todo el horizonte',
        about: 'El juego completo, con las cuatro misiones.',
      },
    },
    goal: (points: number) => `Gana quien llega a ${points} puntos.`,
    missionsOf: (codes: MissionCode[]) =>
      `${plural(codes.length, { one: 'Misión', other: 'Misiones' })}: ${listAnd(codes.map(code => missions[code].name))}.`,
    missions,
    peoples,
    silver,
    cargo,
    /** A hex of this expansion, as a screen reader says it. */
    hex: {
      uncharted: 'hexágono sin explorar',
      den: (strength: number, crews: number) =>
        `${terms.den.one} de fuerza ${strength}, con ${crews === 0 ? 'nadie' : terms.crew.count(crews)}`,
      village: (people: PeopleCode, wants: ResourceCode) =>
        `${terms.village.one} de ${peoples[people]}, que pide ${terms[wants].one}`,
      grove: (blooms: number) => `${terms.grove.one} con ${terms.bloom.count(blooms)}`,
      infirmary: terms.infirmary.one,
    },
    piece: {
      name: {
        wharf: terms.wharf.title,
        ship: terms.voyager.title,
        settlers: terms.settlers.title,
        crew: terms.crew.title,
      },
      needs: {
        wharf: `Necesitas ${terms.settlement.a} en la costa.`,
        ship: `Necesitas ${terms.wharf.a} con mar libre al lado.`,
        load: `Necesitas ${terms.voyager.a} con espacio junto a ${terms.wharf.a}.`,
        freeWharf: `Hay ${terms.raider.a} junto a tu ${terms.wharf.one}: ahí no se puede cargar.`,
        crate: (cards: number) => `Necesitas ${cards} cartas iguales.`,
      },
      anyCrate: terms.crate.title,
      crateCost: (cards: number) => `${cards} cartas iguales`,
      /** Which of several, for who does not see it. */
      shipNamed: (number: number, loads: Cargo[]) =>
        `${terms.voyager.title} ${number}, ${loads.length === 0 ? 'sin carga' : `con ${listAnd(loads.map(cargo))}`}`,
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
      /** The ships that can go on, and the corners where settlers can land. */
      fleet: {
        ask: `Elige ${terms.voyager.a} para moverlo`,
        trial: `¿Fundar ${terms.settlement.a} aquí?`,
        confirm: 'Fundar',
      },
      /** No ship can move, but settlers can go ashore. */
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
      sail: { ask: 'Elige hasta dónde navega', trial: '¿Navegar hasta aquí?', confirm: 'Navegar' },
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
        own: `Coloca tu primer ${terms.voyager.one} junto a ese ${terms.wharf.one}`,
        other: (name: string) => `${name} coloca su primer ${terms.voyager.one}`,
      },
      move_raider: {
        own: `Salió un 7: mueve ${terms.raider.a}`,
        other: (name: string) => `${name} mueve ${terms.raider.a}`,
      },
      raid: {
        own: (names: string[]) => `Elige a quién roba ${terms.raider.the}: ${listOr(names)}`,
        other: (name: string) => `${name} elige a quién roba ${terms.raider.the}`,
      },
      voyage: {
        own: `Mueve tus ${terms.voyager.many} o termina el turno`,
        other: (name: string) => `${name} navega`,
      },
    },
    act: {
      set_sail: 'Zarpar',
      fair_wind: 'Viento a favor',
      land_crew: 'Desembarcar',
      give_crate: `Entregar ${terms.crate.one}`,
      pick_bloom: 'Recoger flor',
      deliver_bloom: 'Entregar flor',
      chase: `Perseguir ${terms.raider.toThe}`,
      /** "Barco 2: Recoger flor", when several ships can act. */
      of: (ship: number, action: string) => `${terms.voyager.title} ${ship}: ${action}`,
      /** "Recoger flor al este", when a ship has two groves beside it. `null`: where it is. */
      at: (action: string, towards: string | null) => `${action} ${towards ?? 'aquí'}`,
      raid: (name: string, cards: number) =>
        `Robar a ${name}, que tiene ${count(cards, { one: 'carta', other: 'cartas' })}`,
    },
    shop: {
      title: 'Una carta a elección',
      about: (price: number, most: number) =>
        `Cuesta ${silver(price)}. Hasta ${most} por turno, antes de zarpar.`,
      have: (amount: number) => silver(amount),
      buy: (resource: ResourceCode, price: number) =>
        `Comprar ${terms[resource].one} por ${silver(price)}`,
      empty: (resources: ResourceCode[]) =>
        `En ${terms.supply.the} no queda ${listOr(resources.map(resource => terms[resource].one))}.`,
      notNow: 'Podrás comprar en tu turno, mientras construyes.',
      noMore: (most: number) => `Ya compraste ${most} en este turno.`,
      missing: (amount: number) => `Te ${amount === 1 ? 'falta' : 'faltan'} ${silver(amount)}.`,
    },
    event: {
      wharf_built: (who: Who) => `${did(who, 'Construiste', 'construyó')} ${terms.wharf.a}.`,
      ship_built: (who: Who) => `${did(who, 'Botaste', 'botó')} ${terms.voyager.a}.`,
      silver_paid: (all: { who: Who; silver: number }[]) =>
        all.map(one => `${did(one.who, 'Recibiste', 'recibió')} ${silver(one.silver)}.`).join(' '),
      card_bought: (who: Who, resource: ResourceCode) =>
        `${did(who, 'Compraste', 'compró')} ${terms[resource].one} con plata.`,
      loaded: (who: Who, what: Cargo) => `${did(who, 'Cargaste', 'cargó')} ${cargo(what)}.`,
      thrown_away: (who: Who, what: Cargo) =>
        `${did(who, 'Tiraste', 'tiró')} ${cargo(what)} por la borda.`,
      sail_set: (who: Who) => `${did(who, 'Zarpaste', 'zarpó')}.`,
      sailed: (who: Who, toll: number) =>
        toll > 0
          ? `${did(who, 'Navegaste', 'navegó')} y ${who.me ? 'pagaste' : 'pagó'} ${silver(toll)} ${terms.raider.toThe}.`
          : `${did(who, 'Navegaste', 'navegó')}.`,
      hexes_charted: (who: Who, found: Content[], paid: number) =>
        `${did(who, 'Descubriste', 'descubrió')} ${listAnd(found.map(content))}${paid > 0 ? ` y ${who.me ? 'ganaste' : 'ganó'} ${silver(paid)}` : ''}.`,
      wind_bought: (who: Who) => `${did(who, 'Pagaste', 'pagó')} por viento a favor.`,
      founded: (who: Who) =>
        `${did(who, 'Fundaste', 'fundó')} ${terms.settlement.a} con ${terms.settlers.many}.`,
      crew_landed: (who: Who) =>
        `${did(who, 'Desembarcaste', 'desembarcó')} ${terms.crew.a} en ${terms.den.a}.`,
      den_fell: (winners: { who: Who; steps: number }[]) =>
        `Cayó ${terms.den.a}: ${listAnd(winners.map(({ who, steps }) => `${who.me ? 'tú' : who.name}, ${count(steps, { one: 'paso', other: 'pasos' })}`))}.`,
      crate_given: (who: Who, people: PeopleCode, befriended: boolean) =>
        befriended
          ? `${did(who, 'Te ganaste', 'se ganó')} la amistad de ${peoples[people]}.`
          : `${did(who, 'Llevaste', 'llevó')} otro ${terms.crate.one} a ${peoples[people]}.`,
      bloom_picked: (who: Who) => `${did(who, 'Recogiste', 'recogió')} ${terms.bloom.a}.`,
      bloom_delivered: (who: Who) =>
        `${did(who, 'Entregaste', 'entregó')} ${terms.bloom.a} en ${terms.infirmary.the}.`,
      raider_moved: (who: Who) => `${did(who, 'Moviste', 'movió')} ${terms.raider.the}.`,
      raider_chased: (who: Who, driven_off: boolean) =>
        driven_off
          ? `${did(who, 'Ahuyentaste', 'ahuyentó')} ${terms.raider.toThe}.`
          : `${capitalize(terms.raider.the)} escapó de ${who.me ? 'ti' : who.name}.`,
      banner_taken: (who: Who, mission: MissionCode) =>
        `${did(who, 'Tomaste', 'tomó')} ${terms.banner.the} de «${missions[mission].name}».`,
    },
  }
}
