import { useEffect, useEffectEvent, useLayoutEffect, useRef, useState } from 'react'
import type { TableCamera } from './camera'
import { drawsWithProcessor, isPatient, needsMeasure, type Level } from './level'
import type { Pace } from './pace'

/** Once the table is laid, the hall may take this long to come. Then there is no shot, in ms. */
const HALL = 1500
/** Nothing new came into the scene for this long: no stop to compile in the middle of the shot. */
const CALM = 200
/** A device whose best frame takes longer would show slides. While it rises, two in a row over JERK. */
const SLOW = 45
const JERK = 110

const isStill = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

interface Opening {
  camera: TableCamera
  pace: Pace
  level: Level
  /** `BoardProps.opensBefore`. */
  before: number | null
  /** The island is on the screen. */
  isLaid: boolean
  /** The walls are in the picture of this level. */
  hasHall: boolean
}

/**
 * The opening shot of a game: the eye begins in a chair at the table, sees the hall, and rises to the
 * view of the game. It is a gift and never a wait: the panels work all the time, any tap or key ends
 * it, and a device that would show it badly does not. Returns what it does now, for the page.
 */
export function useOpening({ camera, pace, level, before, isLaid, hasHall }: Opening) {
  const [state, setState] = useState<'sits' | 'rises' | null>(() => {
    if (before === null || document.hidden || isStill()) return null
    return drawsWithProcessor() && !isPatient() ? null : 'sits'
  })

  // Before the board measures itself for the first time, so that no other view is ever drawn.
  useLayoutEffect(() => {
    if (state === 'sits') camera.sit(() => setState(null))
    // Only at the start. It never comes back in this game.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [camera])

  useEffect(() => () => camera.stand(), [camera])
  // The table was slow to come, and the player acts on the flat board until it is here.
  const isOver = before === null
  useEffect(() => {
    if (isOver) camera.stand()
  }, [camera, isOver])
  // Another level begins with a new picture. The first visit measures the device and may change it
  // before anything moves: then the eye waits in its chair.
  const isRising = state === 'rises'
  useEffect(() => {
    if (isRising) return () => camera.stand()
  }, [camera, level, isRising])

  const isOn = state !== null
  useEffect(() => {
    if (!isOn) return
    const stand = () => camera.stand()
    const hide = () => document.hidden && stand()
    const listening = { capture: true, passive: true }
    // A press ends it in Board3D, which has to know that this one is no choice of a place.
    window.addEventListener('keydown', stand, listening)
    window.addEventListener('wheel', stand, listening)
    document.addEventListener('visibilitychange', hide)
    return () => {
      window.removeEventListener('keydown', stand, listening)
      window.removeEventListener('wheel', stand, listening)
      document.removeEventListener('visibilitychange', hide)
    }
  }, [isOn, camera])

  const rise = useEffectEvent((laid: number, best: number) => {
    const now = performance.now()
    const isPatientPage = isPatient()
    const isLate = now > (before ?? 0) || (!isPatientPage && now - laid > HALL)
    if (isLate) return camera.stand()
    if (!hasHall || needsMeasure() || !pace.isCalm(CALM)) return
    if (!isPatientPage && best > SLOW) return camera.stand()
    camera.rise()
    setState('rises')
  })
  // The best frame so far. The very first one is small, and says nothing about the others.
  const best = useRef(Infinity)
  useEffect(() => {
    if (state !== 'sits') return
    let isFirst = true
    best.current = Infinity
    return pace.onFrame(ms => {
      if (!isFirst) best.current = Math.min(best.current, ms)
      isFirst = false
    })
  }, [state, pace, level])
  useEffect(() => {
    if (state !== 'sits' || !isLaid) return
    const laid = performance.now()
    const timer = setInterval(() => rise(laid, best.current), 50)
    return () => clearInterval(timer)
  }, [state, isLaid])

  useEffect(() => {
    if (!isRising || isPatient()) return
    let jerks = 0
    return pace.onFrame(ms => {
      jerks = ms > JERK ? jerks + 1 : 0
      if (jerks === 2) camera.stand()
    })
  }, [isRising, pace, camera])

  return state
}
