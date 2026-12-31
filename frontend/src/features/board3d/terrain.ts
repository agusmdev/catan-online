import type { Board } from '@/lib/engine/contract'
import type { Terrain } from './palette'

const VARIANTS = ['a', 'b'] as const

const known = new WeakMap<Board, (string | null)[]>()

/** The model of each hex. The first forest is variant a, the next b, then a again. */
export function terrainNodes(board: Board): (string | null)[] {
  const old = known.get(board)
  if (old) return old
  const seen: Partial<Record<Terrain, number>> = {}
  const nodes = board.hexes.map(content => {
    // The sea is under everything, and an expansion has its own models for its hexes.
    if (content.type !== 'land' && content.type !== 'desert') return null
    const type = content.type === 'desert' ? 'desert' : content.terrain
    const before = seen[type] ?? 0
    seen[type] = before + 1
    return `terrain_${type}_${VARIANTS[before % VARIANTS.length]}`
  })
  known.set(board, nodes)
  return nodes
}
