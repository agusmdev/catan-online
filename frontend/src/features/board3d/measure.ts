import type { RootState } from '@react-three/fiber'

export interface Measure {
  /** The middle one of the frames, in ms, until the card has finished. */
  ms: number
  triangles: number
  /** Without shadows, which are drawn only when something changes. */
  calls: number
  /** The same two with the shadows drawn again. */
  withShadows: { triangles: number; calls: number; ms: number }
}

/** Draws a frame and waits for the card: reading one pixel back needs the finished picture. */
function drawOne({ gl, scene, camera }: RootState): number {
  const pixel = new Uint8Array(4)
  const context = gl.getContext()
  const start = performance.now()
  gl.render(scene, camera)
  context.readPixels(0, 0, 1, 1, context.RGBA, context.UNSIGNED_BYTE, pixel)
  return performance.now() - start
}

const middle = (values: number[]) => values.sort((a, b) => a - b)[Math.floor(values.length / 2)]

export function measure(state: RootState, frames = 9): Measure {
  const { gl } = state
  // The first frames make programs and send textures.
  for (let i = 0; i < 2; i++) drawOne(state)
  const ms = middle(Array.from({ length: frames }, () => drawOne(state)))
  const { triangles, calls } = gl.info.render
  gl.shadowMap.needsUpdate = true
  const shadowed = drawOne(state)
  const withShadows = {
    triangles: gl.info.render.triangles,
    calls: gl.info.render.calls,
    ms: shadowed,
  }
  return { ms, triangles, calls, withShadows }
}
