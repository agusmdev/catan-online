import { useEffectEvent, useLayoutEffect, useRef } from 'react'
import type { Stage } from './stage'

export const OUT = 'cubic-bezier(0.23, 1, 0.32, 1)'
export const IN_OUT = 'cubic-bezier(0.77, 0, 0.175, 1)'
const FADE = 160

/** Runs the animations of a scene once, and takes the scene away after the last one. */
export function useScene(stage: Stage, id: number, animate: (element: HTMLElement) => Animation[]) {
  const ref = useRef<HTMLDivElement>(null)
  const run = useEffectEvent(animate)
  useLayoutEffect(() => {
    if (!ref.current) return
    const animations = run(ref.current)
    stage.start(id, animations)
    Promise.all(animations.map(({ finished }) => finished)).then(
      () => stage.end(id),
      () => undefined // Cancelled, below.
    )
    return () => {
      stage.forget(id)
      animations.forEach(animation => animation.cancel())
    }
  }, [stage, id])
  return ref
}

/** The middle of an element on a point of the layer. */
export const at = ({ x, y }: { x: number; y: number }, scale = 1) =>
  `translate(${x}px, ${y}px) translate(-50%, -50%) scale(${scale})`

export const fadeAt = (element: HTMLElement, transform: string, duration: number, delay = 0) =>
  element.animate(
    [
      { transform, opacity: 0 },
      { transform, opacity: 1, offset: FADE / duration },
      { transform, opacity: 1, offset: 1 - FADE / duration },
      { transform, opacity: 0 },
    ],
    { duration, delay }
  )

/** A scene is invisible except while it plays. */
export const sceneClass = 'absolute top-0 left-0 opacity-0'
