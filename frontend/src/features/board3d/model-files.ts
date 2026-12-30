/** One GLB of public/assets3d, as vite-plugin.ts describes it. */
export interface ModelFile {
  /** With the hash of its content, so that a browser never keeps an old one. */
  url: string
  bytes: number
  /** `<family>.low.glb`: only the low level loads it, in place of `<family>.glb`. */
  low: boolean
  /** Its meshes are compressed: they need a decoder. */
  meshopt: boolean
  nodes: string[]
}

type Triple = [number, number, number]

interface HallLight {
  name: string
  type: 'spot' | 'directional' | 'point' | 'hemisphere'
  color: string
  ground?: string
  intensity: number
  position?: Triple
  target?: Triple
  angle?: number
  penumbra?: number
  decay?: number
  distance?: number
  shadow?: {
    mapSize: number
    near: number
    far: number
    bias: number
    normalBias: number
    radius: number
  }
  /** Only the high level has it. */
  level?: string
}

export interface HallTime {
  exposure: number
  background: string
  environment: { file: string; intensity: number }
  /** The picture of the walls, behind the table. */
  room: string
  lights: HallLight[]
  flames: boolean
}

/** public/assets3d/hall_light.json: how to use it is in assets/src3d/hall/README.md. */
export interface Hall {
  day: HallTime
  night: HallTime
  /** The picture of the small waves. Added by vite-plugin.ts. */
  waves: string
  props: Record<string, { at: Triple; radius: number; height: number }>
}
