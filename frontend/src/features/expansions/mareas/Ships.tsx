import { layoutOf } from '@/features/board/geometry'
import { boardStyle } from '@/features/board/Sprite'
import type { PieceSpot } from '@/features/expansions/parts'
import type { Board, Colour, PublicView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'

/** Written out, so that Tailwind finds them. */
const SAIL: Record<Colour, string> = {
  blue: 'fill-player-blue',
  red: 'fill-player-red',
  orange: 'fill-player-orange',
  white: 'fill-player-white',
  green: 'fill-player-green',
  brown: 'fill-player-brown',
}

const HULL = 'M4 15.5h16l-2.8 5H6.8Z'
const CANVAS = 'M12 3v10H4.8C7.8 10.6 10.2 7 12 3Zm1.6 2.4c2.4 1.8 4 4.4 4.6 7.6h-4.6Z'

/** The sign of a ship in the panels. */
export const ShipIcon = ({ className }: { className?: string }) => (
  <svg
    aria-hidden
    viewBox="0 0 24 24"
    className={cn('shrink-0 fill-none stroke-current', className)}
    strokeWidth="2"
    strokeLinejoin="round"
  >
    <path d={HULL} />
    <path d={CANVAS} />
  </svg>
)

/** Size of a ship in the pixels of the world. */
const SIZE = 58

/** A plain ship on an edge, until the painted ones are here. */
function Ship({ board, edge, colour }: { board: Board; edge: number; colour: Colour }) {
  const { x, y } = layoutOf(board).edgeMiddles[edge]
  return (
    <svg
      viewBox="0 0 24 24"
      className="absolute -translate-1/2 overflow-visible stroke-ink"
      style={{ ...boardStyle({ x, y }), width: SIZE, height: SIZE }}
      strokeWidth="1.4"
      strokeLinejoin="round"
    >
      <path d={HULL} className="fill-parchment" />
      <path d={CANVAS} className={SAIL[colour]} />
    </svg>
  )
}

/** Where a ship may go, or goes. */
export const ShipGhost = (props: { spot: PieceSpot; view: PublicView; colour: Colour }) => (
  <Ship board={props.view.board} edge={props.spot.id} colour={props.colour} />
)

/** Every ship that was built. */
export function Ships({ view }: { view: PublicView }) {
  if (view.expansion?.type !== 'mareas') return null
  return view.expansion.ships.map(
    (seat, edge) =>
      seat !== null && (
        <div key={edge} data-piece={`ship-${edge}`}>
          <Ship board={view.board} edge={edge} colour={view.players[seat].colour} />
        </div>
      )
  )
}
