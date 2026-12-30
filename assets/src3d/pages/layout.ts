/**
 * Writes island.json: every piece on the table of the landing page, where the game puts it. Run it
 * after a change to landing-view.ts, from frontend/src: cp it there, `bun layout.ts ../../assets/src3d/pages/island.json`.
 */
import { harbourNode, harbourSpot, harbourTurn, cornerSpots, edgeSpots, hexSpots, robberSpot, settlementPose } from '@/features/board3d/world'
import { terrainNodes } from '@/features/board3d/terrain'
import { landingView } from '@/features/home/landing-view'

const { board, robber, buildings, roads, players } = landingView.public
const colour = (seat: number) => players[seat].colour
const items = [
  ...terrainNodes(board).map((node, hex) => ({ node, ...hexSpots[hex] })),
  ...board.ports.map(port => ({ node: harbourNode(port), ...harbourSpot(port.edge), turn: harbourTurn(port.edge) })),
  ...buildings.flatMap((building, corner) =>
    building
      ? [{ node: building.piece, ...cornerSpots[corner], ...(building.piece === 'settlement' && settlementPose(corner)), colour: colour(building.seat) }]
      : []
  ),
  ...roads.flatMap((seat, edge) => {
    if (seat === null) return []
    const { x, z, turn } = edgeSpots[edge]
    return [{ node: 'road', x, z, turn, colour: colour(seat) }]
  }),
  { node: 'robber', ...robberSpot(robber) },
]
const numbers = board.hexes.flatMap((hex, index) => (hex.type === 'land' ? [{ ...hexSpots[index], value: hex.number }] : []))
await Bun.write(process.argv[2], JSON.stringify({ items, numbers }, null, 1) + '\n')
console.log(items.length, numbers.length)
