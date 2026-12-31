import { BOARD, type SeatView } from '@/lib/engine/contract'
import { isExpansionTarget, type BoardTarget } from '../aim'

/**
 * Targets for the developer page. They are not the legal moves: every free place is offered,
 * which is the hardest case for a finger.
 */
export const offers = {
  none: () => [],
  corners: ({ public: { buildings }, seat }: SeatView) =>
    BOARD.corners.flatMap(({ corner }): BoardTarget[] => {
      const building = buildings[corner]
      if (!building) return [{ at: 'corner', id: corner, as: 'settlement' }]
      return building.seat === seat && building.piece === 'settlement'
        ? [{ at: 'corner', id: corner, as: 'city' }]
        : []
    }),
  edges: ({ public: { roads } }: SeatView) =>
    BOARD.edges
      .filter(({ edge }) => roads[edge] === null)
      .map(({ edge }): BoardTarget => ({ at: 'edge', id: edge, as: 'road' })),
  hexes: ({ public: { robber } }: SeatView) =>
    BOARD.hexes
      .filter(({ hex }) => hex !== robber)
      .map(({ hex }): BoardTarget => ({ at: 'hex', id: hex, as: 'robber' })),
} satisfies Record<string, (view: SeatView) => BoardTarget[]>

export type OfferName = keyof typeof offers

/** The view after the player to move takes a target. */
export function placed(view: SeatView, target: BoardTarget): SeatView {
  const next = { ...view.public }
  const { seat } = view
  if (target.as === 'robber') next.robber = target.id
  else if (target.as === 'road')
    next.roads = next.roads.map((owner, edge) => (edge === target.id ? seat : owner))
  else if (!isExpansionTarget(target)) {
    const building = { seat, piece: target.as }
    next.buildings = next.buildings.map((old, corner) => (corner === target.id ? building : old))
  }
  return { ...view, public: next }
}
