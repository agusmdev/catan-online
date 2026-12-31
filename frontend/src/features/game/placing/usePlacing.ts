import { useCallback, useEffect, useEffectEvent, useMemo, useRef, useState } from 'react'
import { toast } from 'sonner'
import {
  isExpansionPiece,
  isExpansionTarget,
  sameTarget,
  type BoardTarget,
  type ExpansionPiece,
} from '@/features/board/aim'
import type { BoardProps } from '@/features/board/Board'
import { placeKey } from '@/features/board/geometry'
import { t } from '@/i18n/es'
import type { Move, SeatView } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import { insteadOf, offersOf, quietTargets, textOf, type ExpansionOffer } from './expansion'
import {
  askedPiece,
  expansionStateOf,
  isOnBoard,
  momentOf,
  moveTo,
  targetOf,
  targetsFor,
  whyNot,
  type BuildPiece,
  type Piece,
  type WantedPiece,
} from './pieces'

/** What placing needs to know about the game: the `Play` of the game screen fits. */
export interface PlacingGame {
  view: SeatView
  /** Null when the rules engine did not load, or when this person does not play now. */
  legal: LegalLookup | null
  /** A move is on its way, or there is no connection. */
  busy: boolean
  send: (move: Move) => void
}

export interface Placing {
  /** What is being placed, or null. While it is set, show the PlacingBar. */
  piece: Piece | null
  /** The trial: the player pointed there and has not confirmed. */
  selection: BoardTarget | null
  /** The place under the mouse. */
  aimed: BoardTarget | null
  /** Its move is on its way to the server. */
  pending: BoardTarget | null
  /** Why the piece the player asked for cannot be built, in one sentence. */
  reason: string | null
  /** The player asked to build and may leave it. False when the rules ask for the piece. */
  optional: boolean
  /** In a later step of a move in several: `cancel` goes back to the one before. */
  isLaterStep: boolean
  /** What the player took from the panel, when it is about a piece of the expansion. */
  offer: ExpansionOffer | null
  /** `confirm` would do something now. */
  canConfirm: boolean
  /** The player wants to build: the buy panel calls it. */
  start: (piece: WantedPiece) => void
  /** Changes between what the phase asks for and what may go in its place, or null. */
  swap: { label: string; act: () => void } | null
  /** Takes the trial back, and leaves the placing when it is optional, or the last step. Also Escape. */
  cancel: () => void
  /** Sends the trial. Also Enter. */
  confirm: () => void
  /** For the PlacingBar, which grows with the text: the board makes room for it. */
  measureBar: (bar: HTMLElement | null) => (() => void) | undefined
  /** Its height in CSS pixels, or 0 while there is none. */
  barHeight: number
  /** From its upper edge to the lower edge of the window, or 0 while there is none. */
  barReach: number
  /** For the board: `<Board view={view} {...placing.board} />`. */
  board: Required<
    Pick<BoardProps, 'targets' | 'quiet' | 'selection' | 'pending' | 'onPick' | 'onAim' | 'insets'>
  >
}

const NONE: BoardTarget[] = []
const BUILD: readonly BuildPiece[] = ['road', 'settlement', 'city']
/** The least room for the PlacingBar at the bottom of the board, in CSS pixels, and its margins. */
const BAR = { least: 124, margins: 16 }
const NO_BAR = {}
const NO_SIZE = { barHeight: 0, barReach: 0 }
/** After a confirmation the bar stays this long, so that the second tap of a double tap hits it. */
const SETTLE = 450

interface Draft {
  /** From `momentOf`: a draft of another moment is gone. */
  moment: string
  piece: WantedPiece | null
  /** What was asked for after it, in a move of several steps. The last one is being placed. */
  steps: readonly ExpansionPiece[]
  target: BoardTarget | null
  /**
   * The last move about a piece of the expansion, and the state that it was for. The draft is done
   * when that has changed.
   */
  sent: { move: Move; target: BoardTarget; state: string } | null
}
const NO_STEPS: readonly ExpansionPiece[] = []

/**
 * Placing roads, settlements, cities and the robber: choose, try, confirm. Everything follows from
 * the view and the move on its way, so an update, a refusal or a lost turn needs no cleaning up.
 *
 * @param pendingMove The move that the server has not answered yet (`live.pending?.message.move`).
 * @param isBarBelow The PlacingBar is not over the board, so the board needs no room for it.
 */
export function usePlacing(
  game: PlacingGame | null,
  pendingMove: Move | null,
  isBarBelow = false
): Placing {
  const [draft, setDraft] = useState<Draft | null>(null)
  const [aimedAt, setAimed] = useState<BoardTarget | null>(null)
  const [settling, setSettling] = useState<(Pick<Placing, 'offer'> & { piece: Piece }) | null>(null)

  const [{ barHeight, barReach }, setBar] = useState(NO_SIZE)
  const measureBar = useCallback((bar: HTMLElement | null) => {
    if (!bar) return
    const observer = new ResizeObserver(() => {
      // The bar itself still rises to its place. What it stands in does not move.
      const { top } = (bar.parentElement ?? bar).getBoundingClientRect()
      setBar({ barHeight: bar.offsetHeight, barReach: Math.ceil(window.innerHeight - top) })
    })
    observer.observe(bar)
    return () => {
      observer.disconnect()
      setBar(NO_SIZE)
    }
  }, [])

  const view = game?.view ?? null
  const legal = game?.legal ?? null
  const phase = view?.public.phase
  const isAsked = !!view?.public.must_act.includes(view.seat)
  const moment = view ? momentOf(view) : ''
  const isDone = !!view && !!draft?.sent && draft.sent.state !== expansionStateOf(view)
  if (isDone) setDraft(null)
  const current = draft?.moment === moment && !isDone ? draft : null
  const asked = view && legal && isAsked ? askedPiece(view, legal) : null
  const mayBuild = !!legal && phase?.type === 'main' && isAsked
  const wanted = mayBuild ? (current?.piece ?? null) : null
  const steps = (asked || wanted ? current?.steps : null) ?? NO_STEPS
  // Where the base game asks for a road, an expansion may take a ship. With no place for the road it
  // is the only one.
  const other = view && legal && asked ? insteadOf(view, legal.expansion, asked) : null
  const hasBase = !!view && !!legal && !!asked && targetsFor(view, legal, asked).length > 0
  const isOther = !!other && (current?.piece === other || !hasBase)
  const active = steps.at(-1) ?? (isOther ? other : asked) ?? wanted

  const sentBase = useMemo(() => targetOf(pendingMove), [pendingMove])
  const sent = pendingMove && current?.sent?.move === pendingMove ? current.sent.target : sentBase
  const pending = view && sent && (isExpansionTarget(sent) || !isOnBoard(view, sent)) ? sent : null
  // On its way: the trial has become the pending piece. After a refusal the player chooses again.
  if (sent && current?.target) setDraft({ ...current, target: null })

  const isStill = !pending && !settling
  const targets = useMemo(
    () => (view && legal && active && isStill ? targetsFor(view, legal, active) : NONE),
    [view, legal, active, isStill]
  )
  const quiet = useMemo(() => {
    if (!view || !legal || !mayBuild || active || !isStill || pendingMove) return NONE
    const base = BUILD.flatMap(piece => targetsFor(view, legal, piece))
    return [...base, ...quietTargets(view, legal.expansion, base)]
  }, [view, legal, mayBuild, active, isStill, pendingMove])
  const among = (target: BoardTarget | null | undefined) =>
    targets.find(offered => target && sameTarget(offered, target)) ?? null
  const selection = among(current?.target)
  const aimed = among(aimedAt)
  const isLaterStep = steps.length > 0
  const mayLeave = !!wanted || isLaterStep
  const reason = view && legal && active && mayLeave && isStill ? whyNot(view, legal, active) : null
  const piece = pending?.as ?? settling?.piece ?? active
  const optional = mayLeave && isStill
  const taken =
    view && legal && wanted && isExpansionPiece(wanted)
      ? offersOf(view, legal.expansion).find(offer => offer.piece === wanted)
      : null
  const offer = taken ?? settling?.offer ?? null
  const canConfirm = !!selection && !game?.busy

  const pick = (target: BoardTarget) => {
    const first = isOther ? other : asked || target.as === 'robber' ? null : (wanted ?? target.as)
    if (isExpansionTarget(target) && target.next) {
      asksFocus.current = true
      setDraft({ moment, piece: first, steps: [...steps, target.next], target: null, sent: null })
    } else setDraft({ moment, piece: first, steps, target, sent: null })
  }
  const start = (next: WantedPiece | null) => {
    asksFocus.current = true
    setDraft({ moment, piece: next, steps: NO_STEPS, target: null, sent: null })
  }
  const swap =
    view && other && hasBase && asked && isStill
      ? {
          label: isOther
            ? t.placing.swap[asked as keyof typeof t.placing.swap]
            : (textOf(view.public, other).swap ?? ''),
          act: () => start(isOther ? null : other),
        }
      : null
  const cancel = () => {
    // A trial taken back keeps the choice between the two pieces that may go there.
    if (!isLaterStep && isOther && hasBase && selection) return start(other)
    if (!isLaterStep) return setDraft(null)
    asksFocus.current = true
    setDraft({ moment, piece: wanted, steps: steps.slice(0, -1), target: null, sent: null })
  }
  const confirm = () => {
    const move = view && legal && selection && moveTo(view, legal, selection)
    if (!game || !move || !canConfirm || settling) return
    setSettling({ piece: selection.as, offer })
    if (current && isExpansionTarget(selection)) {
      setDraft({ ...current, sent: { move, target: selection, state: expansionStateOf(view) } })
    }
    game.send(move)
  }

  useEffect(() => {
    if (!settling) return
    const timer = setTimeout(() => setSettling(null), SETTLE)
    return () => clearTimeout(timer)
  }, [settling])

  const asksFocus = useRef(false)
  useKeyboard({
    piece,
    selection,
    optional,
    confirm,
    cancel,
    asksFocus,
    offer: targets.length > 0 ? `${moment} ${active}` : null,
  })
  useNotices(view, moment, selection, pendingMove)

  return {
    piece,
    selection,
    aimed,
    pending,
    reason,
    optional,
    isLaterStep,
    offer,
    canConfirm,
    start,
    swap,
    cancel,
    confirm,
    measureBar,
    barHeight,
    barReach,
    board: {
      targets,
      quiet,
      selection,
      pending,
      onPick: pick,
      onAim: setAimed,
      insets:
        piece && !isBarBelow ? { bottom: Math.max(BAR.least, barHeight + BAR.margins) } : NO_BAR,
    },
  }
}

const hasDialog = () => document.querySelector('[role="dialog"], [role="alertdialog"]') !== null

interface KeyboardInput extends Pick<
  Placing,
  'piece' | 'selection' | 'optional' | 'confirm' | 'cancel'
> {
  /** The player has just asked to build, from a panel. */
  asksFocus: { current: boolean }
  /** Changes with each new set of offered places. Null while there are none. */
  offer: string | null
}

/** Enter confirms and Escape cancels. A person at the keyboard finds the focus on the places. */
function useKeyboard({ offer, asksFocus, ...state }: KeyboardInput) {
  const usesKeys = useRef(false)

  const onKeyDown = useEffectEvent((event: KeyboardEvent) => {
    const { piece, selection, optional, confirm, cancel } = state
    if (!piece || event.defaultPrevented || event.repeat || hasDialog()) return
    if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return
    if (event.key === 'Escape' && (selection || optional)) cancel()
    else if (event.key === 'Enter' && selection) {
      // Enter on another control, or on another place, belongs to that one.
      const control = (event.target as Element).closest<HTMLElement>(
        'button, a, input, select, textarea, [tabindex]'
      )
      const place = control?.dataset.target
      const isOther = place ? usesKeys.current && place !== placeKey(selection) : !!control
      if (isOther) return
      confirm()
    } else return
    event.preventDefault()
  })
  useEffect(() => {
    const keys = (event: KeyboardEvent) => {
      onKeyDown(event)
      if (event.key === 'Tab' || event.key === 'Enter' || event.key === ' ') usesKeys.current = true
    }
    const pointer = () => {
      usesKeys.current = false
    }
    window.addEventListener('keydown', keys)
    window.addEventListener('pointerdown', pointer, true)
    return () => {
      window.removeEventListener('keydown', keys)
      window.removeEventListener('pointerdown', pointer, true)
    }
  }, [])

  useEffect(() => {
    if (!offer || !usesKeys.current) return
    let frame = 0
    const focus = () => {
      // The panel that started this gives the focus back to its button when it has closed.
      if (hasDialog()) {
        frame = requestAnimationFrame(focus)
        return
      }
      if (asksFocus.current || document.activeElement === document.body) {
        document.querySelector<HTMLElement>('[data-target]')?.focus({ preventScroll: true })
      }
      asksFocus.current = false
    }
    frame = requestAnimationFrame(focus)
    return () => cancelAnimationFrame(frame)
  }, [offer, asksFocus])
}

/** Says why a trial went away by itself, and when the card of free roads finds no place. */
function useNotices(
  view: SeatView | null,
  moment: string,
  selection: BoardTarget | null,
  pendingMove: Move | null
) {
  const last = useRef({ view, moment, selection, pendingMove })
  useEffect(() => {
    const before = last.current
    last.current = { view, moment, selection, pendingMove }
    if (!view || !before.view || moment === before.moment) {
      if (!view || view === before.view) return
    }
    if (before.selection && !before.pendingMove && !pendingMove && moment !== before.moment) {
      toast.info(t.placing.gone, { description: t.placing.goneHint })
    }
    if (!before.view) return
    const own = view.public.players[view.seat]
    const ownBefore = before.view.public.players[view.seat]
    // R-DEV-9: the card is spent, and the phase of the free roads never came.
    if (
      own.played.road_building > ownBefore.played.road_building &&
      own.roads_left === ownBefore.roads_left &&
      (view.public.phase.type === 'main' || view.public.phase.type === 'roll')
    ) {
      toast.info(t.placing.noFreeRoad)
    }
  }, [view, moment, selection, pendingMove])
}
