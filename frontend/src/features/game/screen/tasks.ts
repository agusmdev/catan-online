/**
 * The things that take the place of the shop: discard and trade. TaskPanel puts the
 * right one beside the hand, or in a sheet on a small screen, with its title. Each component gets
 * only these props, and decides nothing about where it is.
 */
import { partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import type { SeatView } from '@/lib/engine/contract'
import type { Play } from './table'

export interface TaskProps {
  play: Play
  /** The player is done with it: closes the sheet, or brings the shop back. */
  onDone: () => void
  /** Trades: make something new. */
  onNew: () => void
  /** Trades: look at what is open, or make something new. */
  start?: 'open' | 'new'
}

/** `expansion`: what a phase of the expansion asks for in a panel. */
export type TaskName = 'discard' | 'trade' | 'expansion'

/** What the rules ask of this player now, with no choice. */
export function askedTask({ legal, view }: Play): TaskName | null {
  if (legal?.discard) return 'discard'
  const isAsked = view.public.must_act.includes(view.seat)
  return legal && isAsked && expansionTitle(view) !== null ? 'expansion' : null
}

/** The title of the panel that this phase of the expansion asks for, or null. */
function expansionTitle({ public: { phase } }: SeatView): string | null {
  return phase.type === 'expansion' ? (partsOf(phase.phase).Task?.title(phase.phase) ?? null) : null
}

export const taskTitle = (task: TaskName, view: SeatView) =>
  task === 'expansion' ? (expansionTitle(view) ?? '') : t.game.screen[task].title
