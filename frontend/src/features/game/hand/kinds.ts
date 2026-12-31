import { partsOf } from '@/features/expansions/registry'
import {
  BOARD,
  RESOURCE_VALUES,
  type CardKind,
  type PublicView,
  type SeatView,
} from '@/lib/engine/contract'

/** What the expansion of a game changes about cards, or nothing. */
export const cardPartsOf = ({ expansion }: Pick<PublicView, 'expansion'>) =>
  (expansion && partsOf(expansion).cards) ?? {}

/** The kinds of card in this game, always in this order. */
export const kindsOf = (view: Pick<PublicView, 'expansion'>): readonly CardKind[] => [
  ...RESOURCE_VALUES,
  ...(cardPartsOf(view).goods ?? []),
]

/** What something costs this player now. */
export const costOf = (
  { public: view }: SeatView,
  item: 'road' | 'settlement' | 'city' | 'development'
) => (item === 'road' && cardPartsOf(view).roadCost?.(view)) || BOARD.costs[item]
