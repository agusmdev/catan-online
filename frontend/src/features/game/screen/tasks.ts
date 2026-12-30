/**
 * The things that take the place of the shop: discard and trade. TaskPanel puts the
 * right one beside the hand, or in a sheet on a small screen, with its title. Each component gets
 * only these props, and decides nothing about where it is.
 */
import { t } from '@/i18n/es'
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

export type TaskName = 'discard' | 'trade'

/** What the rules ask of this player now, with no choice. */
export function askedTask({ legal }: Play): TaskName | null {
  return legal?.discard ? 'discard' : null
}

export const taskTitle = (task: TaskName) => t.game.screen[task].title
