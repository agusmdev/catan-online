import { capitalize, count, plural } from './format'

/**
 * The words of the game, from section 2 of contracts/rules.md. This is the only
 * place that spells them: every other text is composed from them, so changing a
 * word here (its gender too) changes the whole game. e2e/i18n.spec.ts checks it.
 */
export interface TermWord {
  gender: 'm' | 'f'
  one: string
  many: string
  /** Always takes plural articles and adjectives ("los cereales"). */
  pluralOnly?: boolean
}

export const termWords = {
  // Resources
  resource: { gender: 'f', one: 'materia prima', many: 'materias primas' },
  wood: { gender: 'f', one: 'madera', many: 'maderas' },
  brick: { gender: 'f', one: 'arcilla', many: 'arcillas' },
  wool: { gender: 'f', one: 'lana', many: 'lanas' },
  wheat: { gender: 'm', one: 'cereales', many: 'cereales', pluralOnly: true },
  ore: { gender: 'm', one: 'mineral', many: 'minerales' },
  // Goods of Murallas
  good: { gender: 'f', one: 'manufactura', many: 'manufacturas' },
  tile: { gender: 'm', one: 'azulejos', many: 'azulejos', pluralOnly: true },
  ale: { gender: 'f', one: 'cerveza', many: 'cervezas' },
  steel: { gender: 'm', one: 'acero', many: 'aceros' },
  // The rest of Murallas
  landmark: { gender: 'm', one: 'hito', many: 'hitos' },
  wall: { gender: 'f', one: 'muralla', many: 'murallas' },
  ruin: { gender: 'f', one: 'ciudad en ruinas', many: 'ciudades en ruinas' },
  banner: { gender: 'm', one: 'estandarte', many: 'estandartes' },
  raid: { gender: 'f', one: 'Mesnada del Cuervo', many: 'Mesnadas del Cuervo' },
  action_card: { gender: 'm', one: 'edicto', many: 'edictos' },
  // Terrains
  forest: { gender: 'm', one: 'bosque', many: 'bosques' },
  hills: { gender: 'm', one: 'cerro', many: 'cerros' },
  pasture: { gender: 'm', one: 'pasto', many: 'pastos' },
  fields: { gender: 'm', one: 'sembrado', many: 'sembrados' },
  mountains: { gender: 'f', one: 'montaña', many: 'montañas' },
  desert: { gender: 'm', one: 'desierto', many: 'desiertos' },
  // Pieces
  road: { gender: 'f', one: 'carretera', many: 'carreteras' },
  settlement: { gender: 'm', one: 'poblado', many: 'poblados' },
  city: { gender: 'f', one: 'ciudad', many: 'ciudades' },
  robber: { gender: 'm', one: 'ladrón', many: 'ladrones' },
  // Expansions
  ship: { gender: 'm', one: 'velero', many: 'veleros' },
  corsair: { gender: 'm', one: 'corsario', many: 'corsarios' },
  fair: { gender: 'm', one: 'mercado', many: 'mercados' },
  // Voyages (contracts/voyages.md)
  wharf: { gender: 'm', one: 'embarcadero', many: 'embarcaderos' },
  voyager: { gender: 'm', one: 'navío', many: 'navíos' },
  settlers: { gender: 'm', one: 'pobladores', many: 'pobladores', pluralOnly: true },
  crew: { gender: 'f', one: 'tripulación', many: 'tripulaciones' },
  crate: { gender: 'm', one: 'fardo', many: 'fardos' },
  bloom: { gender: 'f', one: 'flor de luna', many: 'flores de luna' },
  raider: { gender: 'm', one: 'corsario', many: 'corsarios' },
  den: { gender: 'm', one: 'escondite', many: 'escondites' },
  village: { gender: 'f', one: 'aldea', many: 'aldeas' },
  grove: { gender: 'm', one: 'jardín de luna', many: 'jardines de luna' },
  fever: { gender: 'f', one: 'fiebre', many: 'fiebres' },
  hoard: { gender: 'm', one: 'botín', many: 'botines' },
  favour: { gender: 'm', one: 'favor', many: 'favores' },
  // Cards. The names of single cards are proper names, in upper case.
  development: { gender: 'f', one: 'carta de desarrollo', many: 'cartas de desarrollo' },
  knight: { gender: 'm', one: 'Caballero', many: 'Caballeros' },
  road_building: { gender: 'f', one: 'Carreteras', many: 'Carreteras', pluralOnly: true },
  year_of_plenty: { gender: 'm', one: 'Invento', many: 'Inventos' },
  monopoly: { gender: 'm', one: 'Monopolio', many: 'Monopolios' },
  victory_point: { gender: 'm', one: 'punto de victoria', many: 'puntos de victoria' },
  longest_road: { gender: 'f', one: 'Mayor ruta comercial', many: 'Mayores rutas comerciales' },
  largest_army: { gender: 'm', one: 'Mayor ejército', many: 'Mayores ejércitos' },
  // Board
  port: { gender: 'm', one: 'puerto', many: 'puertos' },
  supply: { gender: 'f', one: 'reserva', many: 'reservas' },
  disc: { gender: 'f', one: 'ficha numerada', many: 'fichas numeradas' },
  hex: { gender: 'm', one: 'hexágono de terreno', many: 'hexágonos de terreno' },
  corner: { gender: 'f', one: 'encrucijada', many: 'encrucijadas' },
  edge: { gender: 'm', one: 'camino', many: 'caminos' },
  // Rules
  distance_rule: {
    gender: 'f',
    one: 'regla de la distancia',
    many: 'reglas de la distancia',
  },
  player_trade: { gender: 'm', one: 'comercio interior', many: 'comercios interiores' },
  supply_trade: { gender: 'm', one: 'comercio marítimo', many: 'comercios marítimos' },
  setup: { gender: 'f', one: 'fase de fundación', many: 'fases de fundación' },
} satisfies Record<string, TermWord>

export type TermCode = keyof typeof termWords
export type TermWords = Record<TermCode, TermWord>

export type ResourceCode = 'wood' | 'brick' | 'wool' | 'wheat' | 'ore'
/** The kind of a card in a hand: a resource, or a good of Murallas. */
export type CardCode = ResourceCode | 'tile' | 'ale' | 'steel'

/**
 * True for "agua", "hacha", "águila": a feminine word that starts with a
 * stressed a takes "el" and "un" in the singular. Without an accent, the first
 * syllable is the stressed one only when a single syllable follows it.
 */
const startsWithStressedA = (text: string) =>
  /^h?(á|a[iuy]?[^aeiouáéíóú\s]+([iu]?[aeo]|[aeo][iu]|[iu])[ns]?(?=\s|$))/i.test(text)

/** A word with everything a sentence needs, so no text spells an article or an ending by hand. */
function createTerm({ gender, one, many, pluralOnly = false }: TermWord) {
  const feminine = gender === 'f'
  const singular =
    feminine && !startsWithStressedA(one) ? { the: 'la', a: 'una' } : { the: 'el', a: 'un' }
  const pluralArticles = feminine ? { the: 'las', a: 'unas' } : { the: 'los', a: 'unos' }
  const articles = pluralOnly ? pluralArticles : singular
  const contracts = articles.the === 'el'
  /** By the number, or by the word itself when there is no number. */
  const form = (value: number | undefined, one: string, other: string) =>
    value === undefined ? (pluralOnly ? other : one) : plural(value, { one, other })

  return {
    /** "carretera" */
    one,
    /** "carreteras" */
    many,
    /** "Carretera": a title, a label or the start of a sentence. */
    title: capitalize(one),
    titleMany: capitalize(many),
    /** "la carretera", "los cereales" */
    the: `${articles.the} ${one}`,
    /** "las carreteras" */
    theMany: `${pluralArticles.the} ${many}`,
    /** "una carretera" */
    a: `${articles.a} ${one}`,
    /** "de la carretera", "del poblado" */
    ofThe: contracts ? `del ${one}` : `de ${articles.the} ${one}`,
    /** "a la carretera", "al ladrón" */
    toThe: contracts ? `al ${one}` : `a ${articles.the} ${one}`,
    /** "1 carretera", "3 carreteras". A word that is always plural counts cards: "1 carta de cereales". */
    count: (value: number) =>
      count(
        value,
        pluralOnly ? { one: `carta de ${one}`, other: `cartas de ${many}` } : { one, other: many }
      ),
    /**
     * An adjective that ends in o/a, given without its ending:
     * `${road.the} ${road.agree('colocad')}` -> "la carretera colocada".
     * With a number it goes with count(): agree('colocad', 3) -> "colocadas".
     */
    agree: (stem: string, value?: number) => {
      const countsCards = pluralOnly && value !== undefined
      const ending = feminine || countsCards ? 'a' : 'o'
      return stem + form(value, ending, `${ending}s`)
    },
    /**
     * A verb whose subject is the word: verb('falta', 'faltan') -> "faltan" for "cereales".
     * With a number it goes with count(): verb('falta', 'faltan', 2) -> "faltan".
     */
    verb: (singularForm: string, pluralForm: string, value?: number) =>
      form(value, singularForm, pluralForm),
  }
}

export type Term = ReturnType<typeof createTerm>
export type Terms = Record<TermCode, Term>

export function createTerms(words: TermWords): Terms {
  return Object.fromEntries(
    Object.entries(words).map(([code, word]) => [code, createTerm(word)])
  ) as Terms
}
