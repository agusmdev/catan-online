import { positions } from '/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/frontend/src/features/board/dev/positions'
import { layoutOf } from '/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/frontend/src/features/board/geometry'
for (const name of ['voyagesFull', 'voyagesFullSmall'] as const) {
  const { board, buildings, roads, players, expansion } = positions[name].public
  const { map } = layoutOf(board)
  const count: Record<string, number> = {}
  buildings.forEach((b, c) => { if (!b) return; const k = `${b.piece} ${board.hexes.some((h, i) => h.type === 'sea' && map.hexes[i].corners.includes(c)) ? 'coast' : map.corners[c].hexes.length < 3 ? 'rim' : 'inland'}`; count[k] = (count[k] ?? 0) + 1 })
  const kinds: Record<string, number> = {}; board.hexes.forEach(h => { kinds[h.type] = (kinds[h.type] ?? 0) + 1 })
  console.log(name, players.length, count, 'roads', roads.filter(r => r !== null).length, kinds, (expansion as any).game.players.flatMap((p: any) => p.ships.map((s: any) => s.hex)).length, (expansion as any).game.raiders)
}
