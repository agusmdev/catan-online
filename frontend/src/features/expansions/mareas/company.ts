import { layoutOf } from '@/features/board/geometry'
import type { Hex, Port, PublicView } from '@/lib/engine/contract'
import { mareasOf } from './goal'

/** What is on a hex of the sea before the corsair comes: on both boards it then stands aside. */
export function companyOf(view: PublicView, hex: Hex): { ports: Port[]; isShared: boolean } {
  const { edges } = layoutOf(view.board).map.hexes[hex]
  const scene = mareasOf(view)?.scene
  const ports = view.board.ports.filter(({ edge }) => edges.includes(edge))
  const isBuilt =
    (scene?.type === 'faros' && scene.lights.some(light => light.hex === hex)) ||
    (scene?.type === 'guarida' && scene.lair === hex)
  return { ports, isShared: isBuilt || ports.length > 0 }
}
