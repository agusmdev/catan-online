/**
 * Caravanas on the 3D board: the models of `thingsOf`, at the places of places3d.ts. Only its games
 * download this: import nothing of it but through `Layer3D.load` of the expansion.
 */
import { useMemo } from 'react'
import { Instances, type Item } from '@/features/board3d/Instances'
import { addOutlines, BIT } from '@/features/board3d/outline'
import outlines from '@/features/board3d/outlines.caravanas.json'
import { Rimmed } from '@/features/board3d/Rimmed'
import { worldOf } from '@/features/board3d/world'
import type { Colour, Corner, Edge, PublicView, Seat } from '@/lib/engine/contract'
import type { Ghost3DProps, Layer3DProps, PieceSpot, Scene3D } from '../parts'
import {
  beaconStand,
  caravanStand,
  millStand,
  raiderStands,
  riderStand,
  wagonStands,
  type Stand,
} from './places3d'
import { across, FROM } from './pieces'
import { thingsOf } from './things'
import { useGlide, type Traveller } from './useGlide'

addOutlines(outlines, {
  bridge: BIT.road,
  settler_road: BIT.road,
  settler_settlement: BIT.house,
  rider: BIT.rider,
  wagon: BIT.rider,
  beacon: BIT.rider,
})

/** As dark as the land, so they need the pale edge of the robber. */
const RIMMED = new Set(['coast_raider', 'mill', 'caravan'])

/** One model on the table. */
interface Piece {
  node: string
  item: Item
  /** Pale: the player chooses where it goes next, or it is not there yet. */
  isPale?: boolean
}

/** The same pieces, together by their model. */
function groupsOf(pieces: readonly Piece[]) {
  const groups = new Map<string, { node: string; isPale: boolean; items: Item[] }>()
  for (const { node, item, isPale = false } of pieces) {
    const key = `${node} ${isPale}`
    const group = groups.get(key) ?? { node, isPale, items: [] }
    group.items.push(item)
    groups.set(key, group)
  }
  return [...groups]
}

function Pieces({
  pieces,
  models,
  lifts,
  ghost = false,
}: Pick<Ghost3DProps, 'models'> &
  Partial<Pick<Layer3DProps, 'lifts'>> & { pieces: readonly Piece[]; ghost?: boolean }) {
  const groups = useMemo(() => groupsOf(pieces), [pieces])
  return groups.map(([key, { node, isPale, items }]) => {
    const props = { model: models.get(node), items, lifts, ghost: ghost || isPale }
    return RIMMED.has(node) ? (
      <Rimmed key={key} {...props} isAngular />
    ) : (
      <Instances key={key} {...props} />
    )
  })
}

// ---- What never moves ----

/** Stretches along the river, and at each of its corners what is not river. */
function riverPieces(view: PublicView, river: readonly Edge[]): Piece[] {
  const { map, cornerSpots, edgeSpots } = worldOf(view.board)
  const wet = new Map<Corner, Corner[]>()
  for (const edge of river) {
    const [a, b] = map.edges[edge].corners
    wet.set(a, [...(wet.get(a) ?? []), b])
    wet.set(b, [...(wet.get(b) ?? []), a])
  }
  const stretches = river.map((edge): Piece => {
    const { x, z, turn } = edgeSpots[edge]
    return { node: 'river', item: { key: `river-${edge}`, x, z, turn } }
  })
  const ends = [...wet].flatMap(([corner, others]): Piece[] => {
    const spot = cornerSpots[corner]
    const towards = (other: Corner) => {
      const { x, z } = cornerSpots[other]
      return Math.atan2(spot.z - z, x - spot.x)
    }
    const { hexes, neighbours } = map.corners[corner]
    if (hexes.length < 3) {
      const turn = towards(others[0]) + Math.PI
      return [{ node: 'river_mouth', item: { key: `river-mouth-${corner}`, ...spot, turn } }]
    }
    return neighbours
      .filter(other => !others.includes(other))
      .map(other => ({
        node: 'river_joint',
        item: { key: `river-joint-${corner}-${other}`, ...spot, turn: towards(other) },
      }))
  })
  return [...stretches, ...ends]
}

// ---- Wagons ----

/** What one order takes on the wagon: where, along its length. */
const LOADS: Record<number, readonly number[]> = { 1: [-0.024], 2: [-0.07, 0.022] }
const BED = 0.068

function wagonPieces(key: string, stand: Stand, colour: Colour, load: number): Piece[] {
  const { x, z, y = 0, turn = 0 } = stand
  const crates = (LOADS[load] ?? []).map(
    (along, index): Piece => ({
      node: 'wagon_load',
      item: {
        key: `${key}-load-${index}`,
        x: x + Math.cos(turn) * along,
        z: z - Math.sin(turn) * along,
        y: y + BED,
        turn,
      },
    })
  )
  return [{ node: 'wagon', item: { key, ...stand, colour } }, ...crates]
}

/** The places of the wagons on a corner by seat. `guest` is one more, that may come. */
function wagonsOn(view: PublicView, corner: Corner, guest: Seat | null): Map<Seat, Stand> {
  const { wagons, workshops } = thingsOf(view)
  const seats = wagons.filter(wagon => wagon.corner === corner).map(({ seat }) => seat)
  if (guest !== null && !seats.includes(guest)) seats.push(guest)
  seats.sort((a, b) => a - b)
  const isFree = !view.buildings[corner] && !workshops.some(shop => shop.corner === corner)
  const stands = wagonStands(view, corner, seats.length, isFree)
  return new Map(seats.map((seat, index) => [seat, stands[index]]))
}

// ---- The layer ----

const activeOf = ({ phase }: PublicView) => ('turn' in phase ? phase.turn.active : null)

/** Everything that stands on the table, and what of it is seen to move. */
function laid(view: PublicView, placing: string | null) {
  const { map, cornerSpots, edgeSpots, hexSpots } = worldOf(view.board)
  const things = thingsOf(view)
  const colourOf = (seat: Seat) => view.players[seat].colour
  const pieces: Piece[] = [
    ...riverPieces(view, things.river),
    ...things.paved.map((edge): Piece => {
      const { x, z, turn } = edgeSpots[edge]
      return { node: 'paving', item: { key: `paving-${edge}`, x, z, turn } }
    }),
    ...things.workshops.map(({ corner, id }) => ({
      node: `workshop_${id + 1}`,
      item: { key: `workshop-${id}`, ...cornerSpots[corner] },
    })),
    ...things.mills.map(({ corner }) => ({
      node: 'mill',
      item: { key: `mill-${corner}`, ...millStand(view, corner) },
    })),
    ...things.raiders.flatMap(({ hex, count }) =>
      raiderStands(view, hex, count).map((stand, index) => ({
        node: 'coast_raider',
        item: { key: `raider-${hex}-${index}`, ...stand },
      }))
    ),
    ...things.beacons.map(({ hex, seat }) => ({
      node: 'beacon',
      item: { key: `beacon-${hex}`, ...beaconStand(view, hex), colour: colourOf(seat) },
    })),
  ]
  const travellers: Traveller[] = []
  const travel = (kind: string, own: Piece[], isLeaving = false) => {
    pieces.push(...own.map(piece => ({ ...piece, isPale: isLeaving })))
    travellers.push({ kind, items: own.map(({ item }) => item), isLeaving })
  }

  if (things.nextFair !== null) {
    // Pale: it goes there when the next round starts.
    const item = { key: 'next-fair', ...hexSpots[things.nextFair] }
    pieces.push({ node: 'fair', item, isPale: true })
  }
  if (things.fair !== null) {
    travel('fair', [{ node: 'fair', item: { key: 'fair', ...hexSpots[things.fair] } }])
  }
  if (things.caravan !== null) {
    const item = { key: 'caravan', ...caravanStand(view, things.caravan) }
    travel('caravan', [{ node: 'caravan', item }], placing === 'lead')
  }
  for (const { edge, seat } of things.riders) {
    const item = { key: `rider-${edge}`, ...riderStand(view, edge), colour: colourOf(seat) }
    travel(`rider-${seat}`, [{ node: 'rider', item }], placing === FROM + edge)
  }
  // Where the wagon may come, the others make room now, and not when it is there.
  const driver = placing === 'drive' ? activeOf(view) : null
  const start = things.wagons.find(({ seat }) => seat === driver)?.corner
  const near = start === undefined ? [] : map.corners[start].neighbours
  for (const { corner, seat, load } of things.wagons) {
    const stand = wagonsOn(view, corner, near.includes(corner) ? driver : null).get(seat)
    if (!stand) continue
    const own = wagonPieces(`wagon-${seat}`, stand, colourOf(seat), load.length)
    travel(`wagon-${seat}`, own, seat === driver)
  }
  return { pieces, travellers }
}

function Layer({ view, models, lifts, placing }: Layer3DProps) {
  const { pieces, travellers } = useMemo(() => laid(view, placing), [view, placing])
  useGlide(lifts, travellers)
  return <Pieces {...{ pieces, models, lifts }} />
}

// ---- While a place is chosen ----

/** The piece on a place where it may go. Nothing for a step that chooses what already stands there. */
function offered({ piece, at, id }: PieceSpot, view: PublicView, colour: Colour): Piece[] {
  const { cornerSpots, edgeSpots } = worldOf(view.board)
  const key = `offer-${at}-${id}`
  const one = (node: string, stand: Stand): Piece[] => [{ node, item: { key, ...stand, colour } }]
  const along = (node: string) => {
    const { x, z, turn } = edgeSpots[id]
    return one(node, { x, z, turn })
  }
  if (piece === 'recruit' || piece.startsWith(FROM)) return one('rider', riderStand(view, id))
  switch (piece) {
    case 'bridge':
      return along('bridge')
    case 'pave':
      return along('paving')
    case 'mill':
      return one('mill', millStand(view, id))
    case 'settlers':
      return at === 'corner' ? one('settler_settlement', cornerSpots[id]) : along('settler_road')
    case 'lead': {
      const { caravan } = thingsOf(view)
      if (caravan === null) return []
      return one('caravan', caravanStand(view, across(view, id, caravan)))
    }
    case 'drive': {
      const seat = view.players.findIndex(player => player.colour === colour)
      const wagon = thingsOf(view).wagons.find(other => other.seat === seat)
      const stand = wagon && wagonsOn(view, across(view, id, wagon.corner), seat).get(seat)
      return stand ? wagonPieces(key, stand, colour, wagon.load.length) : []
    }
    default:
      return []
  }
}

function Ghost({ view, models, colour, pale, whole }: Ghost3DProps) {
  const pieces = (spots: readonly PieceSpot[]) => spots.flatMap(spot => offered(spot, view, colour))
  return (
    <>
      <Pieces pieces={pieces(pale)} models={models} ghost />
      <Pieces pieces={pieces(whole)} models={models} />
    </>
  )
}

export const scene: Scene3D = {
  Layer,
  Ghost,
  land: (view, hex) => (thingsOf(view).lakes.includes(hex) ? 'lake' : null),
  road(view, edge) {
    const { bridges, settlers } = thingsOf(view)
    if (settlers.roads.includes(edge)) return 'settler_road'
    return bridges.some(bridge => bridge.edge === edge) ? 'bridge' : null
  },
  building: (view, corner) =>
    thingsOf(view).settlers.settlements.includes(corner) ? 'settler_settlement' : null,
}
