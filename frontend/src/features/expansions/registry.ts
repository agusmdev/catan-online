import type { ExpansionChoice, PublicView } from '@/lib/engine/contract'
import type { Expansion, ExpansionType } from './parts'

/**
 * Every expansion that the engine knows, each in a file of its own for the browser: only its games
 * and rooms download it. What another file imports of its folder goes to every page. How to add one:
 * docs/ARCHITECTURE.md.
 */
const EXPANSIONS: { [Type in ExpansionType]: () => Promise<Expansion<Type>> } = {
  mareas: async () => (await import('./mareas')).mareas,
  caravanas: async () => (await import('./caravanas')).caravanas,
  voyages: async () => (await import('./voyages')).voyages,
  murallas: async () => (await import('./murallas')).murallas,
}

/** What a room may choose: the complete ones. See backend/app/modules/rooms/expansions.py. */
export const OFFERED: readonly ExpansionType[] = ['mareas', 'caravanas', 'murallas', 'voyages']

const loaded = new Map<ExpansionType, Expansion<ExpansionType>>()
const coming = new Map<ExpansionType, Promise<void>>()

export const isLoaded = (type: ExpansionType) => loaded.has(type)

/** Brings its parts. A file that does not come stays lost, as for any `lazy()`: lib/reload.ts. */
export function loadExpansion(type: ExpansionType): Promise<void> {
  const started = coming.get(type)
  if (started) return started
  const promise = EXPANSIONS[type]().then(parts => {
    loaded.set(type, parts as unknown as Expansion<ExpansionType>)
  })
  coming.set(type, promise)
  return promise
}

/**
 * The parts of the expansion that a choice, phase, event or part of a view belongs to. They are here
 * under a `WithExpansion`, which every page with a game, a replay or a room has around it.
 */
export function partsOf<Type extends ExpansionType>({ type }: { type: Type }): Expansion<Type> {
  const parts = loaded.get(type)
  if (!parts) throw new Error(`The parts of ${type} are not here: this page needs WithExpansion`)
  return parts as unknown as Expansion<Type>
}

/** Whether the game has the robber, cities, development cards and awards of the base game. */
export const hasBaseExtras = ({ expansion }: Pick<PublicView, 'expansion'>) =>
  !expansion || partsOf(expansion).hasBaseExtras !== false

/** Whether the longest road counts, also in a game without the rest of that. */
export const hasLongestRoad = (view: Pick<PublicView, 'expansion'>) =>
  hasBaseExtras(view) || (!!view.expansion && !!partsOf(view.expansion).hasLongestRoad)

/** Whether the free roads of the card may also be a piece of the expansion, now or after the first. */
export const mayMixFree = ({ expansion }: Pick<PublicView, 'expansion'>) =>
  !!expansion && !!partsOf(expansion).pieces?.instead?.('road')

/** Cards left in the development deck, or null in a game without it. */
export const deckOf = (view: PublicView) => (hasBaseExtras(view) ? view.deck_cards : null)

/** The choice that a room gets with this expansion. */
export const startOf = (type: ExpansionType): ExpansionChoice => partsOf({ type }).start

/**
 * Whether a file of models belongs to an expansion: it has its name, or begins with it (`mareas_sea`).
 * A game without it never asks for them.
 */
export const isOwnFile = (family: string) =>
  Object.keys(EXPANSIONS).some(type => family === type || family.startsWith(`${type}_`))
