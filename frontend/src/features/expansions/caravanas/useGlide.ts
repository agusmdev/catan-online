import { useLayoutEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import type { Item } from '@/features/board3d/Instances'
import type { Lifts } from '@/features/board3d/lift'
import { during, easeInOut, hill } from '@/features/board3d/motion/ease'

/** Something that goes from place to place, with what it carries. */
export interface Traveller {
  /** One of this kind that is gone and one that is new are the same: a rider has no name of its own. */
  kind: string
  /** The first one says where it is. */
  items: readonly Item[]
  /** Its player has just chosen where it goes: it stands there already when the move comes back. */
  isLeaving: boolean
}

interface Way {
  keys: string[]
  x: number
  y: number
  z: number
  start: number | null
}

/** In ms, and how high it is lifted over what lies between. */
const TIME = 420
const HOP = 0.16

/** Who changed its place since the last view is seen to go there, as on the flat board. */
export function useGlide(lifts: Lifts, travellers: readonly Traveller[]) {
  const invalidate = useThree(state => state.invalidate)
  const before = useRef<readonly Traveller[]>([])
  const ways = useRef(new Map<string, Way>())

  useLayoutEffect(() => {
    const old = before.current
    before.current = travellers
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const keyOf = ({ items }: Traveller) => items[0].key
    const [was, is] = [old, travellers].map(all => new Map(all.map(one => [keyOf(one), one])))
    const gone = old.filter(one => !is.has(keyOf(one)))
    for (const one of travellers) {
      const last = was.get(keyOf(one)) ?? gone.find(({ kind }) => kind === one.kind)
      if (!last || last.isLeaving || one.isLeaving) continue
      const [from, to] = [last.items[0], one.items[0]]
      const way = { x: from.x - to.x, y: (from.y ?? 0) - (to.y ?? 0), z: from.z - to.z }
      if (Math.hypot(way.x, way.z) < 0.01) continue
      ways.current.set(keyOf(one), { ...way, keys: one.items.map(({ key }) => key), start: null })
    }
    if (ways.current.size > 0) invalidate()
  }, [travellers, invalidate])

  // Before motion/ tells the pieces what changed.
  useFrame(() => {
    if (ways.current.size === 0) return
    const now = performance.now()
    for (const [name, way] of ways.current) {
      const start = way.start ?? now
      const part = during(now - start, 0, TIME)
      const left = 1 - easeInOut(part)
      for (const key of way.keys) {
        if (part >= 1) lifts.drop(key)
        else
          lifts.set(key, { x: way.x * left, y: way.y * left + hill(part) * HOP, z: way.z * left })
      }
      if (part >= 1) ways.current.delete(name)
      else ways.current.set(name, { ...way, start })
    }
    invalidate()
  }, -3)

  useLayoutEffect(() => {
    const all = ways.current
    return () => {
      for (const { keys } of all.values()) keys.forEach(key => lifts.drop(key))
      all.clear()
    }
  }, [lifts])
}
