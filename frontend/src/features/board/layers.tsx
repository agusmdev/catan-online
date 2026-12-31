import { memo } from 'react'
import {
  type Board,
  type Building,
  type Colour,
  type Corner,
  type Piece,
  type PublicPlayer,
  type PublicView,
  type ResourceTerrain,
  type Seat,
} from '@/lib/engine/contract'
import type { FlatParts, Standing } from '@/features/expansions/parts'
import { cn } from '@/lib/utils'
import { BOARD_ART, type Density, type SpriteName } from '@/lib/art'
import { hexPath, layoutOf, shipSprite, type Point } from './geometry'
import { boardStyle, Sprite, UNIT } from './Sprite'

/**
 * The painted layers, from the bottom up. Each one is its own component, and each piece in it is
 * memoised, so a new view changes only the images that differ. Corners, hexes and edges are
 * numbered from the top of the board, which is also the order to paint them in.
 */

/** The first forest gets variant a, the next b, then c, then a again. The desert has only one. */
function tileSprites({ hexes }: Board): (SpriteName | null)[] {
  const { variants } = BOARD_ART
  const seen: Partial<Record<ResourceTerrain, number>> = {}
  return hexes.map((content): SpriteName | null => {
    if (content.type === 'desert') return 'tiles/desert-a'
    // The sea is part of the page, and an expansion paints its own hexes in its layer.
    if (content.type !== 'land') return null
    const before = seen[content.terrain] ?? 0
    seen[content.terrain] = before + 1
    return `tiles/${content.terrain}-${variants[before % variants.length]}`
  })
}

interface LayerProps {
  board: Board
  density: Density
}

export const Tiles = memo(function Tiles({ board, density }: LayerProps) {
  const { hexCentres } = layoutOf(board)
  return tileSprites(board).map(
    (name, hex) => name && <Sprite key={hex} name={name} {...hexCentres[hex]} density={density} />
  )
})

export const Piers = memo(function Piers({ board, density }: LayerProps) {
  const { coastSide, edgeMiddles } = layoutOf(board)
  return board.ports.map(({ edge }) => (
    <Sprite
      key={edge}
      name={`ports/pier-${coastSide(edge)}`}
      {...edgeMiddles[edge]}
      density={density}
    />
  ))
})

export const Ships = memo(function Ships({ board, density }: LayerProps) {
  const { shipPoint } = layoutOf(board)
  return board.ports.map(port => (
    <Sprite key={port.edge} name={shipSprite(port)} {...shipPoint(port.edge)} density={density} />
  ))
})

export const Shields = memo(function Shields({ board, density }: LayerProps) {
  const { hexCentres } = layoutOf(board)
  return board.hexes.map((content, hex) =>
    // The disc of a den is not in the middle: its expansion paints it.
    !('number' in content) || content.type === 'den' ? null : (
      <Sprite
        key={hex}
        name={`tokens/shield-${content.number}`}
        {...hexCentres[hex]}
        density={density}
      />
    )
  )
})

interface PiecesProps {
  board: Board
  players: PublicPlayer[]
  density: Density
  /** What an expansion has in place of some pieces. */
  flat?: FlatParts
  view: PublicView
}

export function Roads({
  board,
  roads,
  players,
  density,
  flat,
  view,
}: PiecesProps & { roads: readonly (Seat | null)[] }) {
  const { map, edgeRuns, edgeMiddles } = layoutOf(board)
  return map.edges.map(({ edge }) => {
    const seat = roads[edge]
    if (seat === null) return null
    const name =
      flat?.road?.(view, edge) ??
      ofPlayer(players, seat, colour => `pieces/road-${colour}-${edgeRuns[edge]}`)
    if (!name) return null
    return (
      <div key={edge} data-piece={`edge-${edge}`}>
        <Sprite name={name} {...edgeMiddles[edge]} density={density} />
      </div>
    )
  })
}

/** The wharf comes in the sheet of its expansion. */
const spriteOf = (piece: Piece, colour: Colour): SpriteName =>
  piece === 'wharf' ? `voyages/wharf-${colour}` : `pieces/${piece}-${colour}`

/** An expansion may have pieces of a seat that is no player (O-EXP). Only it can paint them. */
const ofPlayer = (
  players: PublicPlayer[],
  seat: Seat,
  name: (colour: Colour) => SpriteName
): SpriteName | null => (seat < players.length ? name(players[seat].colour) : null)

export function Buildings({
  board,
  buildings,
  players,
  density,
  replaced,
  flat,
  view,
  placing,
}: PiecesProps & {
  placing: string | null
  buildings: readonly (Building | null)[]
  /** Corners whose settlement gives way to the mark of a city. */
  replaced: readonly Corner[]
}) {
  const { map, cornerPoints } = layoutOf(board)
  const built = map.corners.flatMap(({ corner }) => {
    const building = buildings[corner]
    if (!building || replaced.includes(corner)) return []
    const name =
      flat?.building?.(view, corner) ??
      ofPlayer(players, building.seat, colour => spriteOf(building.piece, colour))
    if (!name) return []
    const node = (
      <div key={corner} data-piece={`corner-${corner}`}>
        <Sprite name={name} {...cornerPoints[corner]} density={density} />
      </div>
    )
    return [{ foot: cornerPoints[corner].y, node }]
  })
  if (!flat?.standing) return built.map(({ node }) => node)
  const standing = flat.standing(view, placing).map(({ key, foot, ...thing }) => ({
    foot,
    node: <Thing key={key} name={key} {...thing} density={density} />,
  }))
  return [...built, ...standing].sort((a, b) => a.foot - b.foot).map(({ node }) => node)
}

/** It glides to its next place, unless the person wants no movement. */
function Thing({
  name: thing,
  sprites,
  at,
  count,
  isLeaving,
  canAct,
  density,
}: Omit<Standing, 'key' | 'foot'> & { name: string; density: Density }) {
  return (
    <div
      data-thing={thing}
      className={cn(
        'absolute top-0 left-0 transition-transform duration-ui ease-in-out motion-reduce:transition-none',
        isLeaving && 'opacity-50'
      )}
      style={{ transform: `translate(${at.x * UNIT}px, ${at.y * UNIT}px)` }}
    >
      {sprites.map(name => (
        <Sprite key={name} name={name} x={0} y={0} density={density} />
      ))}
      {canAct && (
        <span className="absolute top-[4px] left-[-11px] size-[22px] rounded-full border-4 border-ink bg-gold" />
      )}
      {!!count && (
        <span className="absolute top-[-58px] left-[10px] grid size-[34px] place-items-center rounded-full border-3 border-ink bg-parchment text-[24px] leading-none font-bold text-ink">
          {count}
        </span>
      )}
    </div>
  )
}

/** The wash over the hex that the robber blocks. */
export function Blocked({ at }: { at: Point }) {
  const { scale, opacity } = BOARD_ART.blocked
  return (
    <svg className="absolute overflow-visible" style={{ ...boardStyle(at), width: 1, height: 1 }}>
      <path d={hexPath(scale * UNIT)} className="fill-ink" opacity={opacity} />
    </svg>
  )
}

interface RobberProps {
  at: Point
  density: Density
  leaving: boolean
}

/** It turns pale while the player chooses where it goes next. */
export const Robber = ({ at, density, leaving }: RobberProps) => (
  <div data-piece="robber" className={cn(leaving && 'opacity-50')}>
    <Sprite name="pieces/robber" {...at} density={density} />
  </div>
)
