import { useEffect, useEffectEvent, useMemo, useState } from 'react'
import type { ReplayStep } from '@/types/finished-game'

export const SPEEDS = [1, 2, 4, 8]
/** How long a move stays on screen at speed 1. */
const MOVE_MS = 1200

/** 0 before the first turn. */
export const turnOf = ({ view: { public: view } }: ReplayStep) =>
  'turn' in view.phase ? view.phase.turn.number : 0

export interface Playback {
  /** The step on screen. While a later one loads, the last that is here. */
  step: ReplayStep
  /** The step that was asked for. */
  seq: number
  lastSeq: number
  isWaiting: boolean
  isPlaying: boolean
  isAtEnd: boolean
  speed: number
  /** Where each turn begins: [0] is the start of the game. */
  turnStarts: number[]
  turn: number
  toggle: () => void
  changeSpeed: () => void
  /** All of these pause. */
  goTo: (seq: number) => void
  goToTurn: (turn: number) => void
  previousTurn: () => void
}

/**
 * Plays the steps that are here, one after the other. `steps` grows while the rest loads.
 * Null until the first step, or the turn that was asked for, is here.
 */
export function usePlayback(
  steps: ReplayStep[],
  lastSeq: number,
  firstTurn: number
): Playback | null {
  const [chosen, setChosen] = useState<number | null>(null)
  const [wantsToPlay, setWantsToPlay] = useState(false)
  const [speed, setSpeed] = useState(SPEEDS[0])

  const turnStarts = useMemo(() => {
    const starts: number[] = []
    for (const step of steps) starts[turnOf(step)] ??= step.seq
    return starts
  }, [steps])

  const isComplete = steps.length > lastSeq
  const seq = chosen ?? turnStarts[firstTurn] ?? (isComplete ? 0 : null)
  const isAtEnd = seq !== null && seq >= lastSeq
  const isPlaying = wantsToPlay && !isAtEnd
  const isWaiting = seq !== null && seq >= steps.length

  const hasNext = seq !== null && seq + 1 < steps.length
  useEffect(() => {
    if (!isPlaying || !hasNext) return
    const timer = setTimeout(() => setChosen(seq + 1), MOVE_MS / speed)
    return () => clearTimeout(timer)
  }, [isPlaying, hasNext, seq, speed])

  if (seq === null || steps.length === 0) return null
  const step = steps[Math.min(seq, steps.length - 1)]
  const turn = turnOf(step)
  const goTo = (wanted: number) => {
    setWantsToPlay(false)
    setChosen(Math.max(0, Math.min(lastSeq, wanted)))
  }
  const goToTurn = (wanted: number) => goTo(turnStarts[Math.max(0, wanted)] ?? lastSeq)
  return {
    step,
    seq,
    lastSeq,
    isWaiting,
    isPlaying,
    isAtEnd,
    speed,
    turnStarts,
    turn,
    toggle: () => {
      if (isAtEnd) setChosen(0)
      setWantsToPlay(!isPlaying)
    },
    changeSpeed: () => setSpeed(SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length]),
    goTo,
    goToTurn,
    // As in any player: first to the start of this one, then to the one before.
    previousTurn: () => goToTurn(seq > turnStarts[turn] ? turn : turn - 1),
  }
}

/** Space, arrows, Home, End, Page Up and Page Down, wherever the focus is. */
export function usePlaybackKeys(playback: Playback) {
  const onKey = useEffectEvent((event: KeyboardEvent) => {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return
    const target = event.target instanceof Element ? event.target : null
    // These have their own use for the keys.
    if (target?.closest('[role=dialog], select, textarea, [role=region][tabindex]')) return
    const { seq, lastSeq, turn, toggle, goTo, goToTurn, previousTurn } = playback
    const isSlider = target?.matches('input[type=range]')
    const act = {
      ' ': target?.closest('button, a') ? undefined : toggle,
      ArrowLeft: isSlider ? undefined : () => goTo(seq - 1),
      ArrowRight: isSlider ? undefined : () => goTo(seq + 1),
      Home: isSlider ? undefined : () => goTo(0),
      End: isSlider ? undefined : () => goTo(lastSeq),
      PageUp: previousTurn,
      PageDown: () => goToTurn(turn + 1),
    }[event.key]
    if (!act) return
    event.preventDefault()
    act()
  })
  useEffect(() => {
    const listener = (event: KeyboardEvent) => onKey(event)
    window.addEventListener('keydown', listener)
    return () => window.removeEventListener('keydown', listener)
  }, [])
}
