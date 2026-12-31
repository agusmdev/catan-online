import { listAnd, number, plural } from '../format'
import type { ResourceCode, Term, Terms } from '../terms'

type TerrainCode =
  | 'forest'
  | 'hills'
  | 'pasture'
  | 'fields'
  | 'mountains'
  | 'desert'
  // Only on boards of expansions, as the sea
  | 'fair'

type ColourCode = 'blue' | 'orange' | 'red' | 'white' | 'green' | 'brown'

/** The colour of a piece, as an adjective of its word. */
function painted(piece: Term, colour: ColourCode, amount = 1): string {
  if (colour === 'blue') return plural(amount, { one: 'azul', other: 'azules' })
  if (colour === 'orange') return plural(amount, { one: 'naranja', other: 'naranjas' })
  if (colour === 'green') return plural(amount, { one: 'verde', other: 'verdes' })
  if (colour === 'brown') return plural(amount, { one: 'marrón', other: 'marrones' })
  return piece.agree({ red: 'roj', white: 'blanc' }[colour], amount)
}

/** Compass points, as on the page: the top is north. */
const sides = {
  n: 'norte',
  ne: 'noreste',
  e: 'este',
  se: 'sureste',
  s: 'sur',
  sw: 'suroeste',
  w: 'oeste',
  nw: 'noroeste',
}

const runs = {
  v: 'de norte a sur',
  up: 'de suroeste a noreste',
  down: 'de noroeste a sureste',
}

interface AtSea {
  /** The nearest land, from `hex`, and where the place lies from it. */
  hex: string
  side: keyof typeof sides
}

interface Surroundings {
  /** Names of the hexes it touches, from `hex`. */
  hexes: string[]
  sea: boolean
  /** Side of its only hex, when the hexes alone do not tell which one it is. */
  side: keyof typeof sides | null
  /** From `port`. */
  port?: string
}

/** The board: terrains, ports and what a screen reader says about them. */
export const board = (terms: Terms) => {
  const surroundings = ({ hexes, sea, side, port }: Surroundings) =>
    listAnd(sea ? [...hexes, 'mar'] : hexes) +
    (side ? `, al ${sides[side]}` : '') +
    (port ? `, con ${port}` : '')
  const hex = (terrain: TerrainCode | 'sea' | 'fog', disc?: number) => {
    if (terrain === 'sea') return 'mar'
    if (terrain === 'fog') return 'niebla'
    return disc ? `${terms[terrain].one} ${number(disc)}` : terms[terrain].one
  }

  return {
    /** "al este" */
    towards: (side: keyof typeof sides) => `al ${sides[side]}`,
    /** By terrain code. */
    terrain: {
      forest: terms.forest.title,
      hills: terms.hills.title,
      pasture: terms.pasture.title,
      fields: terms.fields.title,
      mountains: terms.mountains.title,
      desert: terms.desert.title,
      fair: terms.fair.title,
    },
    label: 'Tablero',
    /** "bosque 11", "desierto" */
    hex,
    /** "puerto 3:1", "puerto 2:1 de lana" */
    port: (resource?: ResourceCode) =>
      resource ? `${terms.port.one} 2:1 de ${terms[resource].one}` : `${terms.port.one} 3:1`,
    /** "Encrucijada entre bosque 11, cerro 6 y mar" */
    corner: (place: Surroundings) => `${terms.corner.title} entre ${surroundings(place)}`,
    /** "Camino entre bosque 11 y mar, al noreste" */
    edge: (place: Surroundings) => `${terms.edge.title} entre ${surroundings(place)}`,
    /** With no land beside it: "Camino en el mar, al sur de bosque 11". Takes the name of the hex. */
    /** "mar, al noreste de bosque 11" */
    hexAtSea: (name: string, { hex, side }: AtSea) => `${name}, al ${sides[side]} de ${hex}`,
    cornerAtSea: ({ hex, side }: AtSea) =>
      `${terms.corner.title} en el mar, al ${sides[side]} de ${hex}`,
    /** `run`: how it lies on the page. Beside the same land there may be several. */
    edgeAtSea: ({ hex, side, run }: AtSea & { run: keyof typeof runs }) =>
      `${terms.edge.title} en el mar, al ${sides[side]} de ${hex}, ${runs[run]}`,
    /** The name of a group of places the player may choose. */
    places: (piece: 'settlement' | 'city' | 'road' | 'robber') =>
      `Lugares para ${piece === 'robber' ? terms.robber.the : terms[piece].a}`,
    /** The same for a piece of an expansion, with what it asks. */
    placesFor: (ask: string) => `Lugares. ${ask}`,
    /** For the keyboard, with the group of places. */
    placesHint: 'Muévete con las flechas y elige con Enter.',
    /** How the board is drawn: the setting, and what happens when a device cannot do it. */
    view: {
      label: 'Vista',
      open: 'Cambiar la vista',
      options: {
        auto: 'Automática',
        high: '3D alta',
        medium: '3D media',
        low: '3D baja',
        flat: 'Sencilla',
      },
      hints: {
        auto: 'La mejor que tu dispositivo mueve con soltura.',
        high: 'Con sombras finas y todos los detalles.',
        medium: 'Con sombras, para la mayoría de los equipos.',
        low: 'Sin sombras. Gasta menos batería.',
        flat: 'Dibujada en plano, sin 3D.',
      },
      loading: 'Preparando la mesa…',
      failed: 'Pasamos a la vista sencilla',
      failedHint: 'Tu dispositivo no pudo seguir con la mesa en 3D. La partida continúa igual.',
      missingHint: 'La mesa en 3D no terminó de descargarse. La partida continúa igual.',
      lighter: 'Elegimos una vista más ligera',
      lighterHint:
        'Tu dispositivo tardaba mucho en dibujar la mesa. Puedes volver a elegirla en Vista.',
      frozenHint:
        'La última vez la mesa en 3D no llegó a aparecer. Puedes volver a elegirla en Vista.',
      slower: 'Bajamos el detalle de la mesa',
      slowerHint: 'Así se mueve mejor. Puedes cambiarlo en Vista.',
    },
    zoom: { label: 'Zoom', in: 'Acercar', out: 'Alejar', all: 'Ver todo' },
    /** The board in words, for whoever cannot see it. */
    description: {
      terrains: 'Terrenos',
      row: (row: number, hexes: string[]) => `Fila ${number(row)}: ${listAnd(hexes)}.`,
      blocked: (name: string) => `${name} con ${terms.robber.the}`,
      ports: terms.port.titleMany,
      /** Takes the name of the edge. */
      port: (edge: string) => `${edge}.`,
      pieces: 'Construcciones',
      noPieces: 'Todavía no hay construcciones.',
      /** "Ciudad roja. Encrucijada entre bosque 11 y mar." Takes the name of the corner. */
      building: (piece: 'settlement' | 'city' | 'wharf', colour: ColourCode, corner: string) =>
        `${terms[piece].title} ${painted(terms[piece], colour)}. ${corner}.`,
      /** "5 carreteras rojas. Ruta más larga: 4." */
      roads: (colour: ColourCode, roads: number, route: number, hasAward: boolean) =>
        `${terms.road.count(roads)} ${painted(terms.road, colour, roads)}. Ruta más larga: ${number(route)}.` +
        (hasAward ? ` Tiene ${terms.longest_road.the}.` : ''),
      /** "Tramo de 4. Puntas: entre bosque 11 y mar; entre cerro 6 y mar." Takes names of corners. */
      stretch: (roads: number, ends: string[]) =>
        `Tramo de ${number(roads)}. ` +
        (ends.length > 0
          ? `Puntas: ${ends.map(end => end.replace(`${terms.corner.title} `, '')).join('; ')}.`
          : 'Da la vuelta y no tiene puntas.'),
      /** Opens the list of every road of a stretch. */
      eachRoad: `Ver cada ${terms.road.one}`,
    },
    /** The developer page /dev/tablero. */
    dev: {
      title: 'Tablero de prueba',
      title3d: 'Mesa 3D de prueba',
      measure: 'Medir',
      lose: 'Perder la tarjeta gráfica',
      measured: 'Medidas',
      position: 'Posición',
      positions: {
        beginner: 'Principiante',
        late: 'Final',
        crowded: 'Llena',
        cleared: 'Llena, sin piezas',
        empty: 'Vacío',
        voyagesSmall: 'Barcos, 4 jugadores',
        voyagesLarge: 'Barcos, 6 jugadores',
        voyagesFull: 'Barcos, 6 jugadores, llena',
        voyagesFullSmall: 'Barcos, 4 jugadores, llena',
      },
      offer: 'Elegir',
      offers: { none: 'Nada', corners: 'Esquinas', edges: 'Bordes', hexes: 'Terrenos' },
      picked: (name: string) => `Elegido: ${name}`,
      cancel: 'Cancelar',
      place: 'Colocar',
    },
  }
}
