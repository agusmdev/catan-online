import type { ReactNode } from 'react'
import { NumberToken } from '@/components/NumberToken'
import { RESOURCE_FILL, ResourceChip } from '@/components/ResourceChip'
import { GameIcon } from '@/components/GameIcon'
import type { BoardTarget } from '@/features/board/aim'
import { placeName } from '@/features/board/names'
import { t } from '@/i18n/es'
import {
  BOARD,
  RESOURCE_VALUES,
  type SeatView,
  type ViewPhaseRoadBuilding,
} from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { ConfirmBar } from './ConfirmBar'
import { yieldsOf, type BuildPiece, type Yield } from './pieces'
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
    canConfirm,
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
        cancelLabel={text.close}
      />
    )
  }
  const { phase } = view.public
  const isFree = phase.type !== 'main'
  const shown = selection ?? aimed
  const isSettlement = phase.type === 'setup_settlement' && shown?.as === 'settlement'
  // Also for a moment after the answer: the view may already be about another player's turn.
  const isWaiting = !!pending || (!selection && !optional && placing.board.targets.length === 0)
  return (
    <ConfirmBar
      ref={measureBar}
      below={below}
      beside={beside}
      title={
        isWaiting ? text.sending[piece] : selection ? text.trial[selection.as] : ask(view, piece)
      }
      spoken={selection ? `${placeName(view.public.board, selection)}.` : undefined}
      aside={
        shown && aside ? (
          aside(shown)
        ) : isSettlement ? (
          <Yields yields={yieldsOf(view, shown.id)} />
        ) : piece !== 'robber' && !isFree ? (
          <Cost piece={piece} />
        ) : piece !== 'robber' && !pending && selection ? (
          <span className="text-muted-foreground">{text.free}</span>
        ) : null
      }
      hint={isWaiting ? undefined : hintFor(view)}
      onCancel={selection || optional ? cancel : undefined}
      onConfirm={selection ? confirm : undefined}
      confirmLabel={text.confirm[piece]}
      confirmName={text.confirmHere[piece]}
      loading={isWaiting}
      disabled={!canConfirm}
    />
  )
}

/** The card gives 2 roads, but the player may have only one piece left (R-DEV-9). */
const freeRoads = ({ public: { players }, seat }: SeatView, { remaining }: ViewPhaseRoadBuilding) =>
  Math.min(remaining, players[seat].roads_left)

/** One sentence for each thing that can be placed. */
function ask(view: SeatView, piece: NonNullable<Placing['piece']>): string {
  const { phase } = view.public
  if (phase.type === 'setup_settlement') return text.ask.setupSettlement(phase.round)
  if (phase.type === 'setup_road') return text.ask.setupRoad
  if (phase.type === 'road_building') return text.ask.freeRoads(freeRoads(view, phase))
  if (phase.type === 'move_robber') return t.robber.move.ask(phase.cause)
  return text.ask[piece]
}

function hintFor(view: SeatView): string | undefined {
  const { phase } = view.public
  if (phase.type === 'setup_settlement') return text.hint.setupSettlement(phase.round)
  if (phase.type === 'setup_road') return text.hint.setupRoad
  if (phase.type === 'road_building') return text.hint.freeRoads(freeRoads(view, phase))
}

function Cost({ piece }: { piece: BuildPiece }) {
  const cost = BOARD.costs[piece]
  return (
    <span role="group" aria-label={text.cost} className="flex flex-wrap">
      {RESOURCE_VALUES.filter(resource => cost[resource] > 0).map(resource => (
        <ResourceChip key={resource} resource={resource} count={cost[resource]} />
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
