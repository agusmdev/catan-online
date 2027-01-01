import type { ReactNode } from 'react'
import { NumberToken } from '@/components/NumberToken'
import { RESOURCE_FILL, ResourceChip } from '@/components/ResourceChip'
import { GameIcon } from '@/components/GameIcon'
import { isExpansionPiece, type BoardTarget } from '@/features/board/aim'
import { targetName } from '@/features/board/names'
import { mayMixFree, partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import type { ResourceCounts, SeatView, ViewPhaseRoadBuilding } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { costOf } from '../hand/kinds'
import { countOf, kindsIn } from '../hand/resources'
import { ConfirmBar } from './ConfirmBar'
import { textOf } from './expansion'
import { yieldsOf, type Piece, type Yield } from './pieces'
import type { Placing } from './usePlacing'

const text = t.placing

interface PlacingBarProps {
  view: SeatView
  placing: Placing
  /** Under the board and not over it: see ConfirmBar. */
  below?: boolean
  /** Beside the board: see ConfirmBar. */
  beside?: boolean
  /** Replaces what stands beside the title while there is a trial. For the robber: whom it hits. */
  aside?: (target: BoardTarget) => ReactNode
}

/** What to do now, what it costs, and the two buttons. Shows nothing while nothing is placed. */
export function PlacingBar({ view, placing, below, beside, aside }: PlacingBarProps) {
  const {
    piece,
    selection,
    aimed,
    pending,
    reason,
    optional,
    isLaterStep,
    offer,
    canConfirm,
    swap,
    cancel,
    confirm,
    measureBar,
  } = placing
  if (!piece) return null
  if (reason) {
    return (
      <ConfirmBar
        ref={measureBar}
        below={below}
        beside={beside}
        title={reason}
        onCancel={cancel}
        cancelLabel={isLaterStep ? text.back : text.close}
      />
    )
  }
  const words = wordsOf(view, piece)
  const { phase } = view.public
  const isFree = phase.type !== 'main'
  const shown = selection ?? aimed
  const isSettlement = phase.type === 'setup_settlement' && shown?.at === 'corner'
  // Also for a moment after the answer: the view may already be about another player's turn.
  const isWaiting = !!pending || (!selection && !optional && placing.board.targets.length === 0)
  return (
    <ConfirmBar
      ref={measureBar}
      below={below}
      beside={beside}
      title={isWaiting ? words.sending : selection ? words.trial : words.ask}
      spoken={selection ? `${targetName(view.public.board, selection)}.` : undefined}
      aside={
        shown && aside ? (
          aside(shown)
        ) : isSettlement ? (
          <Yields yields={yieldsOf(view, shown.id)} />
        ) : isExpansionPiece(piece) ? (
          offer && (offer.price ?? <Cost cost={offer.cost} />)
        ) : piece !== 'robber' && !isFree ? (
          <Cost cost={costOf(view, piece)} />
        ) : piece !== 'robber' && !pending && selection ? (
          <span className="text-muted-foreground">{text.free}</span>
        ) : null
      }
      hint={isWaiting ? undefined : hintFor(view, piece)}
      // With nothing on trial the button changes to what may go in its place.
      onCancel={selection || optional ? cancel : swap?.act}
      cancelLabel={isLaterStep ? text.back : selection || optional ? undefined : swap?.label}
      onConfirm={selection ? confirm : undefined}
      confirmLabel={words.confirm}
      confirmName={words.confirmHere}
      loading={isWaiting}
      disabled={!canConfirm}
    />
  )
}

/** The card gives 2 roads, but the player may have only one piece left (R-DEV-9). */
const freeRoads = ({ public: { players }, seat }: SeatView, { remaining }: ViewPhaseRoadBuilding) =>
  Math.min(remaining, players[seat].roads_left)

/** What the bar says about a piece, from its question to its button. */
function wordsOf(view: SeatView, piece: Piece) {
  if (isExpansionPiece(piece)) {
    const { ask, trial, confirm } = textOf(view.public, piece)
    return { ask, trial, confirm, sending: text.sendingMove, confirmHere: text.here(confirm) }
  }
  return {
    ask: ask(view, piece),
    trial: text.trial[piece],
    sending: text.sending[piece],
    confirm: text.confirm[piece],
    confirmHere: text.confirmHere[piece],
  }
}

/** One sentence for each thing that can be placed. */
function ask(view: SeatView, piece: keyof typeof text.ask & Piece): string {
  const { phase } = view.public
  if (phase.type === 'setup_settlement') return text.ask.setupSettlement(phase.round)
  if (phase.type === 'setup_road') {
    const { expansion } = view.public
    return (expansion && partsOf(expansion).pieces?.setupRoad) ?? text.ask.setupRoad
  }
  // One by one where the next may be another piece.
  if (phase.type === 'road_building')
    return text.ask.freeRoads(mayMixFree(view.public) ? 1 : freeRoads(view, phase))
  if (phase.type === 'move_robber') return t.robber.move.ask(phase.cause)
  return text.ask[piece]
}

function hintFor(view: SeatView, piece: Piece): string | undefined {
  const { phase } = view.public
  if (phase.type === 'setup_settlement') {
    // What the second one brings can be another thing in an expansion, whose piece says it.
    if (isExpansionPiece(piece) && phase.round === 2) return
    return text.hint.setupSettlement(phase.round)
  }
  if (phase.type === 'setup_road' && piece === 'road') return text.hint.setupRoad
  if (phase.type !== 'road_building') return
  return mayMixFree(view.public)
    ? text.hint.freePieces(phase.remaining)
    : text.hint.freeRoads(freeRoads(view, phase))
}

function Cost({ cost }: { cost: ResourceCounts }) {
  return (
    <span role="group" aria-label={text.cost} className="flex flex-wrap">
      {kindsIn(cost).map(resource => (
        <ResourceChip key={resource} resource={resource} count={countOf(cost, resource)} />
      ))}
    </span>
  )
}

/** The resource, number and dots of each hex around a corner: facts, never advice. */
function Yields({ yields }: { yields: Yield[] }) {
  return (
    <ul aria-label={text.yields} className="flex flex-wrap gap-2">
      {yields.map(({ resource, number }, index) => (
        <li key={index} aria-label={text.yield(resource, number)} className="flex items-center">
          <span
            aria-hidden
            className={cn(
              'art grid size-7 place-items-center rounded-sm border-[1.5px] border-quill',
              RESOURCE_FILL[resource]
            )}
          >
            <GameIcon name={resource} />
          </span>
          <span aria-hidden>
            <NumberToken value={number} className="-ml-0.5 block size-9" />
          </span>
        </li>
      ))}
    </ul>
  )
}
