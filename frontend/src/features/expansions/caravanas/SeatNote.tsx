import { Stat } from '@/features/game/status/Stat'
import { t } from '@/i18n/es'
import type { PublicView, Seat } from '@/lib/engine/contract'
import { factsOf } from './facts'
import { Sign } from './signs'

/** A plate has room for this many beside the numbers of the base game. The others are in the help. */
const ON_PLATE = 2

const statsOf = (view: PublicView, seat: Seat, most: number) =>
  factsOf(view, seat)
    .slice(0, most)
    .map(({ icon, value, text, isAward }) => (
      <Stat
        key={icon}
        icon={<Sign name={icon} />}
        value={value}
        label={text}
        award={isAward && t.caravanas.panel.keeper}
      />
    ))

/** What a player has in this scenario, in the row of their numbers. */
export const SeatNote = ({ view, seat }: { view: PublicView; seat: Seat }) => (
  // Beside a low window one more row for each rival would push the reader's own place out of it. The
  // strip over the plates opens the same numbers.
  <span className="contents [.t3-table[data-layout='side']_.t3-stats_&]:hidden">
    {statsOf(view, seat, ON_PLATE)}
  </span>
)

/** All of it, where there is room. */
export const SeatFacts = ({ view, seat }: { view: PublicView; seat: Seat }) => (
  <span className="inline-flex flex-wrap items-center gap-x-3 gap-y-0.5">
    {statsOf(view, seat, Infinity)}
  </span>
)
