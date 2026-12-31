import type { ExpansionChoice, PublicView } from '@/lib/engine/contract'
import { caravanas } from './caravanas'
import { mareas } from './mareas'
import type { Expansion, ExpansionType } from './parts'
import { voyages } from './voyages'

/** Every expansion that the engine knows. How to add one: docs/ARCHITECTURE.md. */
const EXPANSIONS: { [Type in ExpansionType]: Expansion<Type> } = { mareas, caravanas, voyages }

/** The parts of the expansion that a choice, phase, event or part of a view belongs to. */
export const partsOf = <Type extends ExpansionType>({ type }: { type: Type }): Expansion<Type> =>
  EXPANSIONS[type]

/** Whether the game has the robber, cities, development cards and awards of the base game. */
export const hasBaseExtras = ({ expansion }: Pick<PublicView, 'expansion'>) =>
  !expansion || partsOf(expansion).hasBaseExtras !== false

/** What a room may choose. */
export const OFFERED = (Object.keys(EXPANSIONS) as ExpansionType[]).filter(
  type => EXPANSIONS[type].isComplete
)

/** The choice that a room gets with this expansion. */
export const startOf = (type: ExpansionType): ExpansionChoice => EXPANSIONS[type].start

/** The files of models that belong to an expansion. A game without it never asks for them. */
export const OWN_FILES: ReadonlySet<string> = new Set(
  Object.values(EXPANSIONS).flatMap(({ Layer3D }) => Layer3D?.files ?? [])
)
