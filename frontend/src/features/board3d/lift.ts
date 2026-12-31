/**
 * How far a piece of the table is from its place, while something moves it. motion/ writes here, and the
 * layer of an expansion for the pieces that only it has.
 * `Instances` reads it, and draws again only the pieces that changed since the last frame.
 */
export interface Lift {
  /** Away from its place, in sides of a hexagon. */
  x?: number
  y?: number
  z?: number
  /** Radians, on top of how it stands: around Y, forwards, and to its side. */
  turn?: number
  lean?: number
  roll?: number
  scale?: number
  /** Its height alone, as a factor: pressed or stretched. */
  tall?: number
  isHidden?: boolean
  /** In place of the shade of the item: 1 is full light. */
  shade?: number
}

export class Lifts {
  /** By piece: `corner-12`, `edge-3`, `robber`, `hex-4`, `token-4`. What is not here stands still. */
  readonly now = new Map<string, Lift>()
  /** The pieces that changed for this frame, also those that came to rest. */
  readonly touched = new Set<string>()
  private changed = new Set<string>()

  set(key: string, lift: Lift) {
    const old = this.now.get(key)
    if (old && isSame(old, lift)) return
    this.now.set(key, lift)
    this.changed.add(key)
  }

  /** Back to its place. */
  drop(key: string) {
    if (this.now.delete(key)) this.changed.add(key)
  }

  /** Once for each frame, after the movements and before the pieces are drawn. */
  update() {
    this.touched.clear()
    for (const key of this.changed) this.touched.add(key)
    this.changed.clear()
  }
}

const FIELDS = [
  'x',
  'y',
  'z',
  'turn',
  'lean',
  'roll',
  'scale',
  'tall',
  'isHidden',
  'shade',
] as const
const isSame = (a: Lift, b: Lift) => FIELDS.every(field => a[field] === b[field])
