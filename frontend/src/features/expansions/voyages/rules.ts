import type { VoyagesScenario } from '@/lib/engine/contract'
import data from './rules.json'

/** The numbers of contracts/voyages.md. tools/contracts writes the file. */
export const { costs: COSTS, numbers: NUMBERS, milestones: MILESTONES } = data

/** A way to points that a scenario has (R-VOY-150). */
export type Mission = 'charts' | 'trust' | 'dens' | 'cures'

export const SCENARIOS = data.scenarios as unknown as Record<
  VoyagesScenario,
  { missions: Mission[]; raiders: boolean; points: number }
>

export const hasMission = (scenario: VoyagesScenario, mission: Mission) =>
  SCENARIOS[scenario].missions.includes(mission)

/** A favour that was earned in this part of the turn, and can be used from the next one on (R-VOY-159). */
export const FRESH = 2

/** Whether crews are of any use (R-VOY-135). */
export const hasCrews = (scenario: VoyagesScenario) =>
  SCENARIOS[scenario].raiders || hasMission(scenario, 'dens')
