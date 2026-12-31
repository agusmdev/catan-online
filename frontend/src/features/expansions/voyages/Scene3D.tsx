/**
 * Aguas sin nombre on the 3D board. Only its games download this: import nothing of it but through
 * `Layer3D.load` of the expansion. The measures are those of docs/ART3D.md and
 * assets/src3d/voyages/README.md.
 */
import { useMemo } from 'react'
import { MeshBasicMaterial, RingGeometry } from 'three'
import { Instances, type Item } from '@/features/board3d/Instances'
import type { Model } from '@/features/board3d/models'
import { addOutlines, BIT } from '@/features/board3d/outline'
import outlines from '@/features/board3d/outlines.voyages.json'
import { Rimmed } from '@/features/board3d/Rimmed'
import { shared } from '@/features/board3d/shared'
import { terrainNodes } from '@/features/board3d/terrain'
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

// A crew has a bit of its own, so that its line shows on the ship in front of it.
addOutlines(outlines, { wharf: BIT.house, voyager: BIT.rider, crew_marker: BIT.crew })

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

// ---- Garrisons ----

/** Around the low place of a tile, beside its number: one for each crew that a den can have. */
const CAMP = { x: -0.45, z: 0 }
const CREWS: readonly Spot[] = [
  { x: 0, z: -0.11 },
  { x: -0.09, z: 0.07 },
  { x: 0.09, z: 0.07 },
]
/** Room for one more crew. */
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
      const { holder } = content
      CREWS.forEach((spot, place) => {
        const item = {
          key: `crew-${hex}-${place}`,
          x: hexSpots[hex].x + CAMP.x + spot.x,
          z: hexSpots[hex].z + CAMP.z + spot.z,
        }
        if (place >= content.crews) waiting.push({ ...item, y: 0.045 })
        // The garrison of nobody is darker than any player.
        else if (holder === null) crews.push({ ...item, colour: 'white', shade: 0.28 })
        else crews.push({ ...item, colour: players[holder].colour })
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
  placing,
}: Omit<Layer3DProps, 'level' | 'isNight' | 'camera'> & { game: VoyagesGame }) {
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
      {/* Tarred wood on deep water: without the edge nobody finds it. */}
      {raiders.length > 0 && <Rimmed model={models.get('raider')} items={raiders} lifts={lifts} />}
      {gone.length > 0 && (
        <Instances model={models.get('raider')} items={gone} lifts={lifts} ghost />
      )}
    </>
  )
}

/** Beside the disc of a hex, in the place of the robber of the base game. */
function Fevers({
  view,
  models,
  lifts,
  hexes,
}: Pick<Layer3DProps, 'view' | 'models' | 'lifts'> & { hexes: Hex[] }) {
  const items = useMemo(() => {
    const { robberSpot } = worldOf(view.board)
    return hexes.map((hex): Item => ({ key: `fever-${hex}`, ...robberSpot(hex) }))
  }, [view.board, hexes])
  if (items.length === 0) return null
  return <Instances model={models.get('fever')} items={items} lifts={lifts} />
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
      <Fevers {...{ view, models, lifts }} hexes={game.fevers} />
      <Sea {...{ view, game, models, lifts, placing }} />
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
    const node = ghostPiece(spot, view)
    if (!node) continue
    const key = `offer-${spot.at}-${spot.id}`
    const place =
      spot.at === 'corner'
        ? worldOf(view.board).cornerSpots[spot.id]
        : node === 'fever'
          ? worldOf(view.board).robberSpot(spot.id)
          : joining(view, spot.id, node === 'raider' ? node : 'ship')
    const item = { key, ...place, ...(node !== 'raider' && node !== 'fever' && { colour }) }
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

/**
 * Terrains in the plain shape of the low level, on every level. Of so many hexes each is small on the
 * screen, and all of them with every tree cost more than docs/ART3D.md allows.
 */
const plainOn = ({ hexes }: Board) =>
  hexes.length > SMALL_MAP ? /^terrain_(forest|fields|mountains)/ : /^terrain_forest/

function land({ board }: PublicView, hex: Hex): string | null {
  const usual = terrainNodes(board)[hex]
  return usual && plainOn(board).test(usual) ? `${usual}_low` : null
}

export const scene: Scene3D = {
  Layer,
  Ghost,
  land,
  isDim: (view, hex) =>
    view.expansion?.type === 'voyages' && view.expansion.game.fevers.includes(hex),
  stage: stageOf,
  replaces: piece => piece === 'wharf',
}
