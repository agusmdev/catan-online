/**
 * Aguas sin nombre on the 3D board. Only its games download this: import nothing of it but through
 * `Layer3D.load` of the expansion. The measures are those of docs/ART3D.md and
 * assets/src3d/voyages/README.md.
 */
import { useMemo } from 'react'
import { MeshBasicMaterial, RingGeometry } from 'three'
import { Instances, type Item } from '@/features/board3d/Instances'
import type { Model } from '@/features/board3d/models'
import { Rim } from '@/features/board3d/Rim'
import { shared } from '@/features/board3d/shared'
import { worldOf, type Spot } from '@/features/board3d/world'
import type {
  Board,
  Colour,
  Hex,
  PublicView,
  VoyagesCargo,
  VoyagesGame,
} from '@/lib/engine/contract'
import type { Ghost3DProps, Layer3DProps, PieceSpot, Scene3D } from '../parts'
import { stageOf } from './stage'
import { freeSpot, placesAfloat } from './afloat'
import { ghostPiece, leavingRaider, leavingShip, onSea } from './pieces'
import { Signs } from './Signs3D'

const WATER = -0.1
const SIXTH = Math.PI / 3
/** Hexes of the map for 3 and 4 players. */
const SMALL_MAP = 51

/** The model of a hex that only this expansion has, or null. */
function tileOf(content: Board['hexes'][number]): string | null {
  switch (content.type) {
    case 'uncharted':
    case 'den':
    case 'grove':
    case 'infirmary':
      return `tile_${content.type}`
    case 'village':
      return `tile_village_${content.people}`
    default:
      return null
  }
}

function Tiles({
  board,
  models,
  lifts,
}: { board: Board } & Pick<Layer3DProps, 'models' | 'lifts'>) {
  const tiles = useMemo(() => {
    const groups = new Map<string, Item[]>()
    const { hexSpots } = worldOf(board)
    board.hexes.forEach((content, hex) => {
      const node = tileOf(content)
      if (!node) return
      // Turned by its number, so that the picture says nothing of what lies there.
      const turn = content.type === 'uncharted' ? (hex % 6) * SIXTH : 0
      const item = { key: `hex-${hex}`, ...hexSpots[hex], turn }
      groups.set(node, [...(groups.get(node) ?? []), item])
    })
    return [...groups]
  }, [board])
  return tiles.map(([node, items]) => (
    <Instances key={node} model={models.get(node)} items={items} lifts={lifts} />
  ))
}

/** Sand around every hex that is no sea. Nobody knows yet whether an uncharted one has a coast. */
function Shores({ board, models }: { board: Board } & Pick<Layer3DProps, 'models'>) {
  const shores = useMemo(() => {
    const { hexSpots } = worldOf(board)
    return board.hexes.flatMap(({ type }, hex): Item[] =>
      type === 'sea' || type === 'uncharted'
        ? []
        : [{ key: `shore-${hex}`, ...hexSpots[hex], turn: (hex % 6) * SIXTH }]
    )
  }, [board])
  return <Instances model={models.get('shore_voyages')} items={shores} />
}

// ---- Crews at a den ----

/** Around the low place of a tile, beside its number: one for each crew that makes the den fall. */
const CAMP = { x: -0.45, z: 0 }
const CREWS: Readonly<Record<number, readonly Spot[]>> = {
  2: [
    { x: -0.09, z: 0 },
    { x: 0.09, z: 0 },
  ],
  3: [
    { x: 0, z: -0.11 },
    { x: -0.09, z: 0.07 },
    { x: 0.09, z: 0.07 },
  ],
  4: [
    { x: -0.09, z: -0.1 },
    { x: 0.09, z: -0.1 },
    { x: -0.09, z: 0.08 },
    { x: 0.09, z: 0.08 },
  ],
}
/** A place that still waits for a crew. */
const WAITING: Model = {
  isFinished: false,
  parts: [
    {
      geometry: shared(new RingGeometry(0.044, 0.068, 20).rotateX(-Math.PI / 2)),
      material: shared(new MeshBasicMaterial({ color: '#fff6e2', toneMapped: false })),
      isPlayer: false,
    },
  ],
}

function Crews({ view, models, lifts }: Pick<Layer3DProps, 'view' | 'models' | 'lifts'>) {
  const { board, players } = view
  const { crews, waiting } = useMemo(() => {
    const { hexSpots } = worldOf(board)
    const crews: Item[] = []
    const waiting: Item[] = []
    board.hexes.forEach((content, hex) => {
      if (content.type !== 'den') return
      const seats = content.crews.flatMap((count, seat) => Array<number>(count).fill(seat))
      CREWS[content.strength].forEach((spot, place) => {
        const x = hexSpots[hex].x + CAMP.x + spot.x
        const z = hexSpots[hex].z + CAMP.z + spot.z
        const key = `crew-${hex}-${place}`
        if (place < seats.length) crews.push({ key, x, z, colour: players[seats[place]].colour })
        else waiting.push({ key, x, z, y: 0.045 })
      })
    })
    return { crews, waiting }
  }, [board, players])
  return (
    <>
      {crews.length > 0 && (
        <Instances model={models.get('crew_marker')} items={crews} lifts={lifts} />
      )}
      {waiting.length > 0 && <Instances model={WAITING} items={waiting} isSign />}
    </>
  )
}

// ---- Wharves ----

function Wharves({ view, models, lifts }: Pick<Layer3DProps, 'view' | 'models' | 'lifts'>) {
  const { board, buildings, players } = view
  const wharves = useMemo(() => {
    const { cornerSpots } = worldOf(board)
    return buildings.flatMap((building, corner): Item[] =>
      building?.piece === 'wharf'
        ? [
            {
              key: `corner-${corner}`,
              ...cornerSpots[corner],
              colour: players[building.seat].colour,
            },
          ]
        : []
    )
  }, [board, buildings, players])
  return <Instances model={models.get('wharf')} items={wharves} lifts={lifts} />
}

// ---- What floats ----

/** The holds of a ship, from the bow. Settlers stand between the two that they take. */
const HOLDS = [0.03, -0.055, -0.14]
const HOLD = { y: 0.066, z: 0.018 }

/** The cargo of a ship in its holds. It has the key of the ship: what moves one moves the other. */
function loadOf(ship: Item, cargo: readonly VoyagesCargo[]): { node: string; item: Item }[] {
  const { scale = 1 } = ship
  let hold = 0
  return cargo.map(({ type }) => {
    const size = type === 'settlers' ? 2 : 1
    const x = (HOLDS[hold] + HOLDS[hold + size - 1]) / 2
    hold += size
    return {
      node: `cargo_${type}`,
      item: {
        key: ship.key,
        x: ship.x + x * scale,
        y: (ship.y ?? 0) + HOLD.y * scale,
        z: ship.z + HOLD.z * scale,
        scale,
      },
    }
  })
}

const at = ({ x, z }: Spot, spot: Spot) => ({ x: x + spot.x, y: WATER, z: z + spot.z })

interface Afloat {
  ships: { seat: number; number: number; item: Item; cargo: readonly VoyagesCargo[] }[]
  raiders: { raider: number; item: Item }[]
}

function afloat(board: Board, players: PublicView['players'], game: VoyagesGame): Afloat {
  const { hexSpots } = worldOf(board)
  const all: Afloat = { ships: [], raiders: [] }
  board.hexes.forEach(({ type }, hex) => {
    if (type !== 'sea') return
    const { ships, raider } = onSea(game, hex)
    const places = placesAfloat(ships.length, raider >= 0)
    if (raider >= 0) {
      const item = { key: `raider-${raider}`, ...at(hexSpots[hex], places.raider) }
      all.raiders.push({ raider, item })
    }
    ships.forEach(({ seat, number, ship: { cargo } }, place) => {
      const item = {
        key: `ship-${seat}-${number}`,
        ...at(hexSpots[hex], places.ships[place]),
        scale: places.scale,
        colour: players[seat].colour,
      }
      all.ships.push({ seat, number, item, cargo })
    })
  })
  return all
}

function Fleet({
  ships,
  models,
  lifts,
  ghost = false,
}: Pick<Afloat, 'ships'> & Pick<Layer3DProps, 'models' | 'lifts'> & { ghost?: boolean }) {
  const loads = useMemo(() => {
    const groups = new Map<string, Item[]>()
    for (const { node, item } of ships.flatMap(ship => loadOf(ship.item, ship.cargo))) {
      groups.set(node, [...(groups.get(node) ?? []), item])
    }
    return [...groups]
  }, [ships])
  const hulls = useMemo(() => ships.map(({ item }) => item), [ships])
  if (ships.length === 0) return null
  return (
    <>
      <Instances model={models.get('voyager')} items={hulls} {...{ lifts, ghost }} />
      {loads.map(([node, items]) => (
        <Instances key={node} model={models.get(node)} items={items} {...{ lifts, ghost }} />
      ))}
    </>
  )
}

/** Ships and raiders. The one whose new place is being chosen is pale. */
function Sea({
  view: { board, players, phase },
  game,
  models,
  lifts,
  camera,
  placing,
}: Omit<Layer3DProps, 'level' | 'isNight'> & { game: VoyagesGame }) {
  const all = useMemo(() => afloat(board, players, game), [board, players, game])
  const active = 'turn' in phase ? phase.turn.active : null
  const [ship, raider] = [leavingShip(placing), leavingRaider(placing)]
  const { fleet, leaving } = useMemo(() => {
    const isLeaving = ({ seat, number }: Afloat['ships'][number]) =>
      seat === active && number === ship
    return {
      fleet: all.ships.filter(one => !isLeaving(one)),
      leaving: all.ships.filter(isLeaving),
    }
  }, [all, active, ship])
  const { raiders, gone } = useMemo(() => {
    const items = (isGone: boolean) =>
      all.raiders.flatMap(one => ((one.raider === raider) === isGone ? one.item : []))
    return { raiders: items(false), gone: items(true) }
  }, [all, raider])
  return (
    <>
      <Fleet ships={fleet} {...{ models, lifts }} />
      <Fleet ships={leaving} {...{ models, lifts }} ghost />
      {raiders.length > 0 && (
        <>
          {/* Tarred wood on deep water: without the edge nobody finds it. */}
          <Rim model={models.get('raider')} items={raiders} {...{ lifts, camera }} />
          <Instances model={models.get('raider')} items={raiders} lifts={lifts} />
        </>
      )}
      {gone.length > 0 && (
        <Instances model={models.get('raider')} items={gone} lifts={lifts} ghost />
      )}
    </>
  )
}

function Layer(props: Layer3DProps) {
  const { view, models, lifts, camera, placing } = props
  if (view.expansion?.type !== 'voyages') return null
  const { game } = view.expansion
  return (
    <>
      <Shores board={view.board} models={models} />
      <Tiles board={view.board} {...{ models, lifts }} />
      <Signs board={view.board} camera={camera} />
      <Crews {...{ view, models, lifts }} />
      <Wharves {...{ view, models, lifts }} />
      <Sea {...{ view, game, models, lifts, camera, placing }} />
    </>
  )
}

// ---- What is offered ----

/** Where one more would lie on this hex, beside what is there. */
function joining(
  { board, expansion }: PublicView,
  hex: Hex,
  piece: 'ship' | 'raider'
): Omit<Item, 'key'> {
  const spot = worldOf(board).hexSpots[hex]
  if (expansion?.type !== 'voyages') return { ...spot, y: WATER }
  const { ships, raider } = onSea(expansion.game, hex)
  const places = placesAfloat(ships.length, raider >= 0)
  const taken = [...places.ships, ...(raider >= 0 ? [places.raider] : [])]
  return at(spot, freeSpot(taken, piece))
}

function offered(view: PublicView, colour: Colour, spots: readonly PieceSpot[]) {
  const groups = new Map<string, Item[]>()
  for (const spot of spots) {
    const node = ghostPiece(spot)
    if (!node) continue
    const key = `offer-${spot.at}-${spot.id}`
    const place =
      spot.at === 'corner'
        ? worldOf(view.board).cornerSpots[spot.id]
        : joining(view, spot.id, node === 'raider' ? node : 'ship')
    const item = { key, ...place, ...(node !== 'raider' && { colour }) }
    groups.set(node, [...(groups.get(node) ?? []), item])
  }
  return [...groups]
}

function Ghost({ view, models, colour, pale, whole }: Ghost3DProps) {
  return (
    <>
      {offered(view, colour, pale).map(([node, items]) => (
        <Instances key={`pale-${node}`} model={models.get(node)} items={items} ghost />
      ))}
      {offered(view, colour, whole).map(([node, items]) => (
        <Instances key={`whole-${node}`} model={models.get(node)} items={items} />
      ))}
    </>
  )
}

export const scene: Scene3D = {
  Layer,
  Ghost,
  stage: stageOf,
  replaces: piece => piece === 'wharf',
  plain: ({ hexes }) => (hexes.length > SMALL_MAP ? ['forest', 'fields', 'mountains'] : ['forest']),
}
