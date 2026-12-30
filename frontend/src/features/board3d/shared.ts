/**
 * Shapes and materials that are made once and serve every table of a visit. A renderer listens to
 * each thing that it has drawn until somebody disposes of it, so these would keep every old table
 * with its canvas and its page. `letGo` cuts that: the next table sends them to its card again.
 */
import {
  Mesh,
  type IUniform,
  type Material,
  type Scene,
  type Texture,
  type WebGLRenderer,
} from 'three'

interface Thing {
  dispose: () => void
}
const all = new Set<Thing>()

export function shared<T extends Thing>(thing: T): T {
  all.add(thing)
  return thing
}

/** A copy lives as long as what it was made from. */
export function sharedLike<T extends Thing>(source: Thing, copy: T): T {
  return all.has(source) ? shared(copy) : copy
}

/**
 * three.js shares a picture of its own between all renderers: how rough things shine. True once it
 * was found, which takes one frame.
 */
export function shareShine(gl: WebGLRenderer, scene: Scene): boolean {
  let isFound = false
  scene.traverse(object => {
    const material = object instanceof Mesh ? (object.material as Material) : null
    if (!material) return
    const { uniforms } = gl.properties.get(material) as { uniforms?: Record<string, IUniform> }
    const shine = uniforms?.dfgLUT?.value as Texture | null | undefined
    if (!shine) return
    shared(shine)
    isFound = true
  })
  return isFound
}

/** The table goes away. */
export const letGo = () => all.forEach(thing => thing.dispose())
