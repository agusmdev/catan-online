import type { ExpansionChoice } from '@/lib/engine/contract'
import { caravanas } from './caravanas'
import { mareas } from './mareas'
import type { Expansion, ExpansionType } from './parts'
import { voyages } from './voyages'

/** Every expansion that the engine knows. How to add one: docs/ARCHITECTURE.md. */
const EXPANSIONS: { [Type in ExpansionType]: Expansion<Type> } = { mareas, caravanas, voyages }

/** The parts of the expansion that a choice, phase, event or part of a view belongs to. */
export const partsOf = <Type extends ExpansionType>({ type }: { type: Type }): Expansion<Type> =>
  EXPANSIONS[type]

/** What a room may choose. */
export const OFFERED = (Object.keys(EXPANSIONS) as ExpansionType[]).filter(
  type => EXPANSIONS[type].isComplete
)

/** The choice that a room gets with this expansion. */
export const startOf = (type: ExpansionType): ExpansionChoice => EXPANSIONS[type].start
