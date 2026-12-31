/** The pieces of the expansion of a game, as placing and the panels for building ask for them. */
import {
  expansionPiece,
  pieceName,
  type BoardTarget,
  type ExpansionPiece,
  type ExpansionTarget,
} from '@/features/board/aim'
import { placeKey } from '@/features/board/geometry'
import type { ExpansionType, PieceOffer, PiecePlace, SeatViewOf } from '@/features/expansions/parts'
import { hasBaseExtras, partsOf } from '@/features/expansions/registry'
import { mapResources, NO_RESOURCES, totalOf } from '@/features/game/hand/resources'
import { t } from '@/i18n/es'
import type {
  Move,
  MoveExpansion,
  PublicView,
  ResourceCounts,
  SeatView,
} from '@/lib/engine/contract'

type Moves = readonly MoveExpansion[]

const hasExpansion = (view: SeatView): view is SeatViewOf<ExpansionType> => !!view.public.expansion

/** An offer of the panel for building, and whether the player can take it now. */
export interface ExpansionOffer {
  piece: ExpansionPiece
  name: string
  icon: PieceOffer['icon']
  cost: ResourceCounts
  /** In place of the cards, when it costs something else or nothing. */
  price: string | null
  missing: ResourceCounts
  left: number | null
  possible: boolean
  /** Why it is not possible. */
  reason: string
}

export function offersOf(view: SeatView, moves: Moves): ExpansionOffer[] {
  if (!hasExpansion(view)) return []
  const { pieces } = partsOf(view.public.expansion)
  if (!pieces) return []
  return pieces
    .offers(view, moves)
    .map(({ piece, name, icon, cost: asked, left = null, needs }) => {
      const cards = typeof asked === 'string' ? NO_RESOURCES : { ...NO_RESOURCES, ...asked }
      const missing = mapResources(resource =>
        Math.max(0, cards[resource] - view.own.resources[resource])
      )
      const text = t.hand.buy
      return {
        piece: expansionPiece(piece),
        name,
        icon,
        cost: cards,
        price: typeof asked === 'string' ? asked : totalOf(cards) === 0 ? t.placing.free : null,
        missing,
        left,
        possible: pieces.places(piece, moves, view).length > 0,
        reason:
          left === 0
            ? text.noneLeftOfIt
            : totalOf(missing) > 0
              ? text.missing(missing)
              : (needs ?? (typeof asked === 'string' ? text.notNowOrNoPlace : text.noPlaceForIt)),
      }
    })
}

/** The piece of the expansion that the phase asks for, or null. */
export function askedOf(view: SeatView, moves: Moves): ExpansionPiece | null {
  const { phase } = view.public
  if (!hasExpansion(view)) return null
  const asked =
    phase.type === 'expansion'
      ? partsOf(phase.phase).pieces?.asked(phase.phase, view, moves)
      : partsOf(view.public.expansion).pieces?.askedInstead?.(view)
  return asked ? expansionPiece(asked) : null
}

/** The piece that may go in place of what a phase of the base game asks for, if it can go anywhere. */
export function insteadOf(view: SeatView, moves: Moves, asked: string): ExpansionPiece | null {
  if (!hasExpansion(view) || (asked !== 'road' && asked !== 'robber' && asked !== 'settlement')) {
    return null
  }
  const name = partsOf(view.public.expansion).pieces?.instead?.(asked)
  if (!name) return null
  const piece = expansionPiece(name)
  return placesOf(view, moves, piece).length > 0 ? piece : null
}

/** Whether the piece goes where a settlement may go, with the move of a settlement. */
export const isAsSettlement = ({ public: { expansion } }: SeatView, piece: ExpansionPiece) =>
  !!expansion && !!partsOf(expansion).pieces?.asSettlement?.includes(pieceName(piece))

function placesOf(view: SeatView, moves: Moves, piece: ExpansionPiece): PiecePlace[] {
  if (!hasExpansion(view)) return []
  return partsOf(view.public.expansion).pieces?.places(pieceName(piece), moves, view) ?? []
}

/** Whether a piece of the base game stands there, or, for a step, the piece that is chosen. */
function isTaken({ public: all }: SeatView, { at, id, next }: PiecePlace): boolean {
  if (next !== undefined) return true
  if (at === 'corner') return all.buildings[id] !== null
  if (at === 'edge') return all.roads[id] !== null
  // Without a robber on the table the view still names a hex for it.
  return hasBaseExtras(all) && all.robber === id
}

export const expansionTargets = (view: SeatView, moves: Moves, piece: ExpansionPiece) =>
  placesOf(view, moves, piece).map((place): ExpansionTarget => {
    const { at, id, next, name } = place
    return {
      at,
      id,
      as: piece,
      isTaken: isTaken(view, place),
      ...(name !== undefined && { name }),
      ...(next !== undefined && { next: expansionPiece(next) }),
    }
  })

/**
 * What a tap on the board can begin without the panel. Where a piece of the base game may go too, the
 * tap means that one; and to move a piece the player asks for it first.
 */
export function quietTargets(
  view: SeatView,
  moves: Moves,
  taken: readonly BoardTarget[]
): BoardTarget[] {
  const free = new Map<string, BoardTarget>()
  const known = new Set(taken.map(placeKey))
  for (const { piece } of offersOf(view, moves)) {
    for (const target of expansionTargets(view, moves, piece)) {
      const key = placeKey(target)
      if (!target.next && !known.has(key) && !free.has(key)) free.set(key, target)
    }
  }
  return [...free.values()]
}

export function expansionMove(
  view: SeatView,
  moves: Moves,
  target: ExpansionTarget
): Move | undefined {
  const key = placeKey(target)
  return placesOf(view, moves, target.as).find(place => placeKey(place) === key)?.move
}

export function textOf(view: PublicView, piece: ExpansionPiece) {
  const { expansion } = view
  const text = expansion && partsOf(expansion).pieces?.text(pieceName(piece), view)
  if (!text) throw new Error(`No expansion has the piece ${piece}`)
  return text
}
