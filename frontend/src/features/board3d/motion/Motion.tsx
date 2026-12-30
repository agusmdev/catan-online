import { useEffect, useMemo, useSyncExternalStore } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { PerspectiveCamera } from 'three'
import type { PublicView } from '@/lib/engine/contract'
import type { TableCamera } from '../camera'
import type { Level } from '../level'
import type { Lifts } from '../lift'
import type { Models } from '../models'
import { Brush } from './Brush'
import type { Show } from './Show'

interface MotionProps {
  show: Show
  view: PublicView
  models: Models
  lifts: Lifts
  camera: TableCamera
  level: Level
  isNight: boolean
}

/** What every scene needs sooner or later. The dice bring their own. */
const NODES = [
  'good_wood',
  'good_brick',
  'good_wool',
  'good_wheat',
  'good_ore',
  'road',
  'settlement',
  'banner',
]

/** The place of the movements in the scene: it paints them before each frame while there are any. */
export function Motion({ show, view, models, lifts, camera, level, isNight }: MotionProps) {
  const get = useThree(state => state.get)
  const invalidate = useThree(state => state.invalidate)
  const brush = useMemo(
    () => new Brush(camera, lifts, models, level),
    [camera, lifts, models, level]
  )
  const version = useSyncExternalStore(models.subscribe, models.getVersion, models.getVersion)

  useEffect(() => {
    const close = show.open(brush, () => invalidate())
    return () => {
      close()
      brush.dispose()
    }
  }, [show, brush, invalidate])

  // The programs of the graphics card are made while nobody waits for them.
  const { board } = view
  useEffect(() => {
    const prepare = () => {
      if (show.isPlaying) return
      const { gl, camera: eye, scene } = get()
      brush.warmUp(view, NODES)
      void gl.compileAsync(scene, eye).catch(() => undefined)
    }
    const timer = setTimeout(prepare, 400)
    return () => clearTimeout(timer)
    // The land and its models decide what is needed, not every new piece.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [brush, board, version, show, get])

  // Before the camera and the pieces (Scene.tsx, -1), so that they show this moment.
  useFrame(({ gl, camera: eye }) => {
    if (eye instanceof PerspectiveCamera) show.update(gl, eye, isNight)
    lifts.update()
  }, -2)
  useFrame(({ camera: eye }) => {
    if (eye instanceof PerspectiveCamera) show.look(eye)
  }, -0.5)

  return <primitive object={brush.root} dispose={null} />
}
