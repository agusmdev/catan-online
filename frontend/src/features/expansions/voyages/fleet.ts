/** What the view says about the ships of a player. */
import type { VoyagesCargo, VoyagesShip } from '@/lib/engine/contract'
import { NUMBERS } from './rules'

export const holdsFor = (cargo: VoyagesCargo['type']) =>
  cargo === 'settlers' ? NUMBERS.holds_settlers : NUMBERS.holds_other

export const loadOf = (cargo: readonly VoyagesCargo[]) =>
  cargo.reduce((sum, { type }) => sum + holdsFor(type), 0)

/** How far a ship can still sail in this turn (R-VOY-140). */
export const rangeOf = ({ cargo, sailed }: VoyagesShip) =>
  Math.max(0, NUMBERS.range - loadOf(cargo) - sailed)
