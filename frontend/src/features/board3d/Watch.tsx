import { useContext, useEffect, useEffectEvent, useRef, useSyncExternalStore } from 'react'
import { useFrame, useThree, type RootState } from '@react-three/fiber'
import { toast } from 'sonner'
import { t } from '@/i18n/es'
import type { TableCamera } from './camera'
import {
  abandon,
  drewWell,
  isPatient,
  needsMeasure,
  stepDown,
  takeMeasure,
  type Level,
} from './level'
import { measure } from './measure'
import type { Models } from './models'
import { PaceContext } from './pace'

interface WatchProps {
  camera: TableCamera
  models: Models
  level: Level
  patience: number
  onFail: () => void
  onReady?: (state: RootState) => void
  /** The page wants this level however slow it is. */
  isPinned: boolean
}

/** Moving frames that are judged together, and the time of one of them that is too long, in ms. */
const SAMPLE = 24
const SLOW = 45
/** The first frame takes longer than this, or three in a row more than that: the page is frozen. */
const TOO_LATE = 8000
const TOO_SLOW = 1000

/** Looks after the picture: a lost context, a device that is too slow, and the first measure. */
export function Watch({ camera, models, level, patience, onFail, onReady, isPinned }: WatchProps) {
  const get = useThree(state => state.get)
  const fail = useEffectEvent(onFail)
  const pace = useContext(PaceContext)
  const slow = useEffectEvent((ms: number) => {
    toast.info(t.board.view.lighter, { description: t.board.view.lighterHint })
    abandon(level, ms)
  })
  const ready = useEffectEvent((state: RootState) => onReady?.(state))

  useEffect(() => {
    const { domElement } = get().gl
    let timer: ReturnType<typeof setTimeout> | undefined
    const lost = (event: Event) => {
      event.preventDefault() // Asks the browser to bring it back.
      clearTimeout(timer)
      timer = setTimeout(() => fail(), patience)
    }
    const restored = () => {
      clearTimeout(timer)
      const { gl, invalidate } = get()
      gl.shadowMap.needsUpdate = true
      invalidate()
    }
    domElement.addEventListener('webglcontextlost', lost)
    domElement.addEventListener('webglcontextrestored', restored)
    return () => {
      clearTimeout(timer)
      domElement.removeEventListener('webglcontextlost', lost)
      domElement.removeEventListener('webglcontextrestored', restored)
    }
  }, [get, patience])

  // The first frames decide: a level that freezes the page is given up, whoever chose it.
  useEffect(() => {
    const quit = (ms: number) => {
      over()
      slow(ms)
    }
    let hasFrame = false
    let waited = 0
    let last = performance.now()
    let good = 0
    let late: number[] = []
    const guards = !isPinned && !isPatient()
    const timer = setInterval(() => {
      const now = performance.now()
      // Nobody draws in a hidden tab. A page that froze meanwhile finds the lost time here.
      if (!document.hidden) waited += now - last
      last = now
      if (guards && !hasFrame && waited > TOO_LATE) quit(waited)
      if (hasFrame) clearInterval(timer)
    }, 500)
    const stop = pace.onFrame(ms => {
      const isFirst = !hasFrame
      hasFrame = true
      if (document.hidden) return
      if (ms > TOO_SLOW) {
        late.push(ms)
        // The first one is small: a whole one would take many times longer.
        if (guards && isFirst) return quit(ms * 4)
        if (guards && late.length >= 3) return quit(late.sort((a, b) => a - b)[1])
      } else {
        late = []
        if (++good === 1) drewWell()
      }
      if (good >= 3 || (!guards && late.length + good >= 3)) pace.settle()
      else get().invalidate()
    })
    const over = () => {
      clearInterval(timer)
      stop()
    }
    return over
  }, [pace, get, isPinned])

  // Once the models are here, so that the measure is of the real table.
  const isSettled = useSyncExternalStore(pace.subscribe, pace.isSettled)
  useEffect(() => {
    if (!isSettled) return
    let isGone = false
    void models.load().then(() => {
      requestAnimationFrame(() => {
        if (isGone) return
        ready(get())
        if (needsMeasure() && !document.hidden) takeMeasure(measure(get()).ms)
      })
    })
    return () => {
      isGone = true
    }
  }, [isSettled, models, get])

  const times = useRef<number[]>([])
  useFrame((_state, delta) => {
    // Frames follow each other only while the table moves.
    if (!camera.isMoving || delta > 0.5) return
    times.current.push(delta * 1000)
    if (times.current.length < SAMPLE) return
    const middle = times.current.sort((a, b) => a - b)[SAMPLE / 2]
    times.current = []
    if (middle > SLOW && stepDown(level)) {
      toast.info(t.board.view.slower, { description: t.board.view.slowerHint })
    }
  })
  return null
}
