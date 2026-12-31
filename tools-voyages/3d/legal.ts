import { layoutOf } from '/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/frontend/src/features/board/geometry'
import { readFileSync } from 'node:fs'
for (const n of [1, 2, 3, 4, 5, 6, 7, 8, 9]) {
  let v: any; try { v = JSON.parse(readFileSync(`/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/contracts/examples/engine/View/voyages_${n}.json`, 'utf8')) } catch { continue }
  if (v.type !== 'seat') continue
  const { board, buildings, phase, expansion, must_act } = v.public, { map } = layoutOf(board), g = expansion.game
  const seas = board.hexes.flatMap((h: any, i: number) => h.type === 'sea' ? i : [])
  const mine = g.players[v.seat]?.ships.map((s: any) => s.hex) ?? []
  const at = (piece: string) => buildings.flatMap((b: any, c: number) => b && b.seat === v.seat && b.piece === piece ? c : [])
  const near = (c: number) => seas.filter((h: number) => map.hexes[h].corners.includes(c))
  console.log(n, v.type, 'seat', v.seat, 'act', must_act, phase.type, phase.phase?.phase?.type ?? '', 'ships', mine, 'hex for a new ship', at('wharf').flatMap(near).filter((h: number) => !mine.includes(h) && !g.raiders.includes(h)), 'corner for a wharf', at('settlement').filter((c: number) => near(c).length), 'uncharted', board.hexes.filter((h: any) => h.type === 'uncharted').length)
}
