import type { VoyagesMission, VoyagesScenario } from '@/lib/engine/contract'
import data from './rules.json'

/** The numbers of contracts/voyages.md. tools/contracts writes the file. */
export const { costs: COSTS, numbers: NUMBERS, milestones: MILESTONES } = data

export const SCENARIOS = data.scenarios as unknown as Record<
  VoyagesScenario,
  { missions: VoyagesMission[]; raiders: boolean; points: number }
>
