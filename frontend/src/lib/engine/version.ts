import { reloadOrOffer } from '@/lib/reload'
import type { RulesVersion } from './contract'

/** The version of this build. `tsc` fails here when the contract moves on. */
const RULES_VERSION: RulesVersion = 1

/**
 * The engine refused a view for its version. If the server is ahead, this tab is older than the
 * last deploy: a new page has the new rules. A game that is older than this build finishes on the
 * old rules, and no reload helps. Until then the player goes on without hints.
 */
export function refusedVersion(version: number) {
  if (version > RULES_VERSION) reloadOrOffer(`rules ${version}`)
}
