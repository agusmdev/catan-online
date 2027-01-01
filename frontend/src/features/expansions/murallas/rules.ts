/**
 * The numbers of the rules that no view carries (contracts/murallas.md). This is their only place in
 * the browser: texts and panels take them from here.
 */
export const RULES = {
  /** R-MWIN-1, R-MWIN-2 */
  pointsToWin: 13,
  thrivingPoints: 1,
  landmarkPoints: 2,
  laurelPoints: 3,
  /** R-RUIN-1 */
  ruinPoints: 1,
  /** R-QUART-2: goods for the first, the second and the third quarter of a city. */
  quarterCost: [1, 1, 2],
  /** R-MARK-1: so many of each good. */
  landmarkCost: 1,
  /** R-QUART-5: what a landmark adds to the splendour. */
  landmarkSplendour: 2,
  /** R-EDICT-2, R-CARD-9, R-CARD-11, R-CARD-12 */
  edictCost: 1,
  freeEdicts: ['full_kilns', 'alarm_bell'],
  /** What an edict costs more for who has no quarter of its kind in a standing city. */
  edictWithoutQuarter: 1,
  freeMarches: 3,
  ambush: 2,
  scoutDays: 2,
  /** R-MUR-4, R-BAN-3, R-BAN-6 */
  banners: 3,
  marchSteps: 2,
  topRank: 3,
  /** R-RAID-1, R-RAID-3, R-RAID-4, R-RAID-8 */
  campaigns: 9,
  attackDay: 6,
  firstStrength: 6,
  /** What each attack adds to the next one. */
  strengthStep: 2,
  topStrength: 9,
  /** R-RAID-2: the days of a round, and with how many players it is the long one. A 7 is always 1. */
  roundDays: { few: 1, many: 2 },
  manyPlayers: 5,
  /** R-RAID-5: what a wall and a `watch` add to the defence. */
  wallDefence: 3,
  watchDefence: 1,
  /** R-WALL-1, R-RUIN-3, R-BAN-2, R-BAN-3 */
  costs: {
    wall: { wood: 1, brick: 1, ore: 1 },
    repair: { brick: 1, wheat: 1, ore: 1 },
    recruit: { wool: 1, wheat: 1 },
    march: { wheat: 1 },
  },
} as const
