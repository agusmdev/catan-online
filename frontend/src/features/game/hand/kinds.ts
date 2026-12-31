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

/** More cards than this in hand are too many on a 7 (R-SEVEN-1). */
export const handLimitOf = (view: PublicView, seat: number) =>
  cardPartsOf(view).handLimit?.(view, seat) ?? 7

/** What something costs this player now. */
export function costOf(
  { public: view, seat }: SeatView,
  item: 'road' | 'settlement' | 'city' | 'development'
) {
  const own =
    item === 'road' || item === 'city' ? cardPartsOf(view).costs?.(view, seat)[item] : null
  return own ?? BOARD.costs[item]
}

/** The cards of the expansion in this hand, such as the action cards of Murallas. */
export const ownCardsOf = (view: SeatView) =>
  view.public.expansion && partsOf(view.public.expansion).ownCards?.held(view)
