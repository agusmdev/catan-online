import { useCallback, useEffect, useEffectEvent, useMemo, useRef, useState } from 'react'
import { toast } from 'sonner'
import { sameTarget, type BoardTarget } from '@/features/board/aim'
import type { BoardProps } from '@/features/board/Board'
import { placeKey } from '@/features/board/geometry'
import { t } from '@/i18n/es'
import type { Move, SeatView } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import {
  askedPiece,
  isOnBoard,
  momentOf,
  moveTo,
  targetOf,
  targetsFor,
  whyNot,
  type BuildPiece,
  type Piece,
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
  /** `confirm` would do something now. */
  canConfirm: boolean
  /** The player wants to build: the buy panel calls it. */
  start: (piece: BuildPiece) => void
  /** Takes the trial back, and leaves the placing when it is optional. Also Escape. */
  cancel: () => void
  /** Sends the trial. Also Enter. */
  confirm: () => void
  /** For the PlacingBar, which grows with the text: the board makes room for it. */
  measureBar: (bar: HTMLElement | null) => (() => void) | undefined
  /** Its height in CSS pixels, or 0 while there is none. */
  barHeight: number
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
/** After a confirmation the bar stays this long, so that the second tap of a double tap hits it. */
const SETTLE = 450

interface Draft {
  /** From `momentOf`: a draft of another moment is gone. */
  moment: string
  piece: BuildPiece | null
  target: BoardTarget | null
}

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
  const [settling, setSettling] = useState<Piece | null>(null)

  const [barHeight, setBarHeight] = useState(0)
  const measureBar = useCallback((bar: HTMLElement | null) => {
    if (!bar) return
    const observer = new ResizeObserver(() => setBarHeight(bar.offsetHeight))
    observer.observe(bar)
    return () => {
      observer.disconnect()
      setBarHeight(0)
    }
  }, [])

  const view = game?.view ?? null
  const legal = game?.legal ?? null
  const phase = view?.public.phase
  const isAsked = !!view?.public.must_act.includes(view.seat)
  const moment = view ? momentOf(view) : ''
  const current = draft?.moment === moment ? draft : null
  const asked = legal && phase && isAsked ? askedPiece(phase) : null
  const mayBuild = !!legal && phase?.type === 'main' && isAsked
  const wanted = mayBuild ? (current?.piece ?? null) : null
  const active = asked ?? wanted

  const sent = useMemo(() => targetOf(pendingMove), [pendingMove])
  const pending = view && sent && !isOnBoard(view, sent) ? sent : null
  // On its way: the trial has become the pending piece. After a refusal the player chooses again.
  if (sent && current?.target) setDraft({ ...current, target: null })

  const isStill = !pending && !settling
  const targets = useMemo(
    () => (legal && active && isStill ? targetsFor(legal, active) : NONE),
    [legal, active, isStill]
  )
  const quiet = useMemo(
    () =>
      legal && mayBuild && !active && isStill && !pendingMove
        ? BUILD.flatMap(piece => targetsFor(legal, piece))
        : NONE,
    [legal, mayBuild, active, isStill, pendingMove]
  )
  const among = (target: BoardTarget | null | undefined) =>
    targets.find(offered => target && sameTarget(offered, target)) ?? null
  const selection = among(current?.target)
  const aimed = among(aimedAt)
  const reason = view && legal && wanted && isStill ? whyNot(view, legal, wanted) : null
  const piece = pending?.as ?? settling ?? active
  const optional = !!wanted && isStill
  const canConfirm = !!selection && !game?.busy

  const pick = (target: BoardTarget) =>
    setDraft({ moment, piece: asked || target.as === 'robber' ? null : target.as, target })
  const start = (next: BuildPiece) => {
    asksFocus.current = true
    setDraft({ moment, piece: next, target: null })
  }
  const cancel = () => setDraft(null)
  const confirm = () => {
    const move = legal && selection && moveTo(legal, selection)
    if (!game || !move || !canConfirm || settling) return
    setSettling(selection.as)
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
    canConfirm,
    start,
    cancel,
    confirm,
    measureBar,
    barHeight,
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
