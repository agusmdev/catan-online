/**
 * The numbers of the rules that no view carries (contracts/murallas.md). This is their only place in
 * the browser: texts and panels take them from here, and e2e/murallas.spec.ts compares each one with
 * the engine.
 */
export const RULES = {
  /** R-MWIN-2 */
  pointsToWin: 14,
  /** R-BRANCH-2, R-BRANCH-3, R-MARK-1: goods for each level, and what a level brings. */
  levelCost: [1, 2, 3, 5],
  abilityLevel: 2,
  landmarkLevel: 3,
  /** R-MUR-4, R-BAN-2 */
  banners: 4,
  topRank: 3,
  /** R-RAID-1, R-RAID-2, R-RAID-5 */
  attackDay: 6,
  mostAttacks: 3,
  mostLaurels: 3,
  /** R-DECK-2, R-DECK-3, R-CARD-14 */
  actionsHeld: 4,
  actionsPlayed: 2,
  scoutDays: 2,
  /** R-WALL-3: a seven asks who holds more than this, and more for each wall. */
  handLimit: 7,
  wallCards: 2,
  /** R-WALL-1, R-RUIN-3, R-BAN-1 to R-BAN-3 */
  costs: {
    wall: { wood: 1, brick: 1, ore: 1 },
    repair: { brick: 1, wheat: 1, ore: 1 },
    recruit: { wood: 1, wool: 1 },
    promote: { wool: 1, ore: 1 },
    rally: { wheat: 1 },
  },
} as const
