/**
 * Mareas on the 3D board. Only its games download this: import nothing of it but through
 * `Layer3D.load` of the expansion. The measures are those of assets/src3d/mareas/README.md.
 */
import { memo, useEffect, useMemo } from 'react'
import { MeshStandardMaterial } from 'three'
import { Instances, type Item } from '@/features/board3d/Instances'
import type { Model, Models } from '@/features/board3d/models'
import { hexagon, worldOf, type Spot } from '@/features/board3d/world'
import type { Ghost3DProps, Layer3DProps, PieceSpot, Scene3D, Stage3D } from '../parts'
import type {
  Board,
  Colour,
  MareasFlag,
  MareasScene,
  MareasView,
  PublicView,
} from '@/lib/engine/contract'
import { companyOf } from './company'
import { MOVES_TO, STANDS } from './places'

/** The water, and the beach on which a ship of the coast lies. */
const WATER = -0.1
const BEACH = -0.035
/** A lighthouse that nobody lit has the grey of its stones where the colour of a player would be. */
const STONE = '#8b8478'

/** A ship shows its sail only from this side: half a turn more is the same edge. */
const facing = (turn: number) =>
  turn > Math.PI / 2 ? turn - Math.PI : turn <= -Math.PI / 2 ? turn + Math.PI : turn

function shipOn(board: Board, edge: number, colour: Colour): Item {
  const { map, edgeSpots } = worldOf(board)
  const { x, z, turn } = edgeSpots[edge]
  const y = map.edges[edge].hexes.length > 0 ? BEACH : WATER
  return { key: `ship-${edge}`, x, y, z, turn: facing(turn), colour }
}

const inSea = (board: Board, hex: number, key: string): Item => ({
  key,
  ...worldOf(board).hexSpots[hex],
  y: WATER,
})

/**
 * Where the corsair stands when it shares its hex: towards a corner, so that it leaves the ships on the
 * edges alone. First those near the player, where nothing hides it.
 */
const ASIDE = hexagon(0.6)
const CORNERS = [2, 4, 3, 1, 5, 0].map(corner => ASIDE[corner])
/** The fort is wide: it makes room on the other side, whether the corsair is there or not. */
const FORT = { x: -0.104, z: -0.06 }

const from = (centre: Spot, { x, z }: Spot): Spot => ({ x: centre.x + x, z: centre.z + z })
const fortAt = (board: Board, hex: number): Item => {
  const item = inSea(board, hex, 'fort')
  return { ...item, ...from(item, FORT) }
}

function corsairAt(view: PublicView, hex: number, key: string): Item {
  const centre = inSea(view.board, hex, key)
  const { ports, isShared } = companyOf(view, hex)
  if (!isShared) return centre
  const { harbourSpot } = worldOf(view.board)
  const harbours = ports.map(({ edge }) => harbourSpot(edge))
  const room = (spot: Spot) =>
    Math.min(...harbours.map(({ x, z }) => Math.hypot(x - spot.x, z - spot.z)))
  const spots = CORNERS.map(corner => from(centre, corner))
  // The first one wins a tie, but for what the computer rounds.
  const best = spots.reduce((a, b) => (room(b) > room(a) + 0.01 ? b : a))
  return { ...centre, ...best }
}

/** The same model with its painted parts of plain stone. */
function unlit(model: Model | null): Model | null {
  if (!model) return null
  const stone = new MeshStandardMaterial({ color: STONE, roughness: 0.8 })
  return {
    ...model,
    parts: model.parts.map(part =>
      part.isPlayer ? { ...part, material: stone, isPlayer: false } : part
    ),
  }
}

/** The flame gives its own light. */
function burning(model: Model | null, isNight: boolean): Model | null {
  if (!model) return null
  return {
    ...model,
    parts: model.parts.map(part => {
      const material = (part.material as MeshStandardMaterial).clone()
      material.emissive.set('#ffffff')
      material.emissiveMap = material.map
      material.emissiveIntensity = isNight ? 1.1 : 0.7
      return { ...part, material }
    }),
  }
}

/** What never moves: sand around the land, the fairs, and the fog that is left. */
function Ground({
  board,
  robber,
  models,
  lifts,
}: Pick<Layer3DProps, 'models' | 'lifts'> & Pick<PublicView, 'board' | 'robber'>) {
  const { shores, fairs, fog } = useMemo(() => {
    const { hexSpots } = worldOf(board)
    const shores: Item[] = []
    const fairs: [Item[], Item[]] = [[], []]
    const fog: Item[] = []
    let known = 0
    board.hexes.forEach(({ type }, hex) => {
      const item = { key: `hex-${hex}`, ...hexSpots[hex] }
      // Turned by sixths, so that nobody sees that all of it is one model.
      if (type === 'fog') fog.push({ ...item, turn: ((hex % 6) * Math.PI) / 3 })
      if (type === 'fair') fairs[known++ % 2].push({ ...item, shade: hex === robber ? 0.58 : 1 })
      if (type !== 'sea' && type !== 'fog') shores.push({ ...item, key: `shore-${hex}` })
    })
    return { shores, fairs, fog }
  }, [board, robber])
  return (
    <>
      <Instances model={models.get('shore')} items={shores} />
      <Instances model={models.get('terrain_fair_a')} items={fairs[0]} lifts={lifts} />
      <Instances model={models.get('terrain_fair_b')} items={fairs[1]} lifts={lifts} />
      <Instances model={models.get('fog')} items={fog} />
    </>
  )
}

/** A flag stands beside its building, on no road: the third edge of the corner says on which side. */
function flagAt({ board, buildings, players }: PublicView, { corner, seat }: MareasFlag): Item {
  const { map, cornerSpots } = worldOf(board)
  const { x, z } = cornerSpots[corner]
  const [hex] = map.corners[corner].hexes
  const goesAway = map.hexes[hex].corners.indexOf(corner) % 2 === 0
  return {
    key: `flag-${corner}`,
    x: x + (buildings[corner]?.piece === 'city' ? 0.3 : 0.23),
    z: z + (goesAway ? -0.06 : 0.06),
    colour: players[seat].colour,
  }
}

/** The materials that a model got here in place of those of its file go with it. */
function useOwn(model: Model | null, file: Model | null) {
  useEffect(
    () => () =>
      model?.parts.forEach(({ material }, part) => {
        if (material !== file?.parts[part].material) material.dispose()
      }),
    [model, file]
  )
}

type SceneOf<Type> = Extract<MareasScene, { type: Type }>

/** Kept while the mouse goes from place to place: each new list of items draws all shadows again. */
const Lights = memo(function Lights({
  view,
  scene,
  models,
  isNight,
}: Pick<Layer3DProps, 'view' | 'models' | 'isNight'> & { scene: SceneOf<'faros'> }) {
  const tower = models.get('lighthouse')
  const flame = models.get('lighthouse_flame')
  const dark = useMemo(() => unlit(tower), [tower])
  const fire = useMemo(() => burning(flame, isNight), [flame, isNight])
  useOwn(dark, tower)
  useOwn(fire, flame)
  const place = (hex: number, seat: number | null): Item => ({
    ...inSea(view.board, hex, `light-${hex}`),
    ...(seat !== null && { colour: view.players[seat].colour }),
  })
  const lit = scene.lights.filter(({ seat }) => seat !== null)
  const waiting = scene.lights.filter(({ seat }) => seat === null)
  return (
    <>
      <Instances model={dark} items={waiting.map(({ hex }) => place(hex, null))} />
      <Instances model={tower} items={lit.map(({ hex, seat }) => place(hex, seat))} />
      <Instances model={fire} items={lit.map(({ hex }) => place(hex, null))} isSign />
    </>
  )
})

function Layer(props: Layer3DProps) {
  const { expansion } = props.view
  return expansion?.type === 'mareas' && <AtSea {...props} mareas={expansion} />
}

function AtSea({
  view,
  mareas,
  models,
  lifts,
  isNight,
  placing,
}: Layer3DProps & { mareas: MareasView }) {
  const { scene } = mareas
  // The ship that moves turns pale while its new place is chosen.
  const leaving = placing?.startsWith(MOVES_TO) ? `ship-${placing.slice(MOVES_TO.length)}` : null
  // The scene draws again for every place under the mouse. What stands here changes only with the view.
  const { flags, fort, corsair, still, moving } = useMemo(() => {
    const { board, players } = view
    const { scene, ships, corsair, flags } = mareas
    const fleet = ships.flatMap((seat, edge) =>
      seat === null ? [] : shipOn(board, edge, players[seat].colour)
    )
    return {
      flags: flags.map(flag => flagAt(view, flag)),
      fort: scene.type === 'fortin' ? [fortAt(board, scene.fort)] : [],
      corsair: corsair === null ? [] : [corsairAt(view, corsair, 'corsair')],
      still: fleet.filter(({ key }) => key !== leaving),
      moving: fleet.filter(({ key }) => key === leaving),
    }
  }, [view, mareas, leaving])
  return (
    <>
      <Ground {...{ board: view.board, robber: view.robber, models, lifts }} />
      {scene.type === 'faros' && <Lights {...{ view, scene, models, isNight }} />}
      <Instances model={models.get('flag')} items={flags} />
      {scene.type === 'fortin' && (
        <Instances model={models.get(scene.left > 0 ? 'lair' : 'lair_ruin')} items={fort} />
      )}
      <Instances model={models.get('ship')} items={still} lifts={lifts} />
      {moving.length > 0 && <Instances model={models.get('ship')} items={moving} ghost />}
      {corsair.length > 0 && (
        <Instances
          model={models.get('corsair')}
          items={corsair}
          lifts={lifts}
          ghost={placing === 'corsair'}
        />
      )}
    </>
  )
}

/** Which model an offered place shows, and where. A ship that is chosen stands there already. */
function offered(view: PublicView, colour: Colour, spots: readonly PieceSpot[]) {
  return {
    ship: spots
      .filter(({ at, piece }) => at === 'edge' && !STANDS.includes(piece))
      .map(({ id }) => shipOn(view.board, id, colour)),
    corsair: spots
      .filter(({ at }) => at === 'hex')
      .map(({ id }) => corsairAt(view, id, `at-${id}`)),
  }
}

function Ghosts({
  models,
  spots,
  view,
  colour,
  pale,
}: {
  models: Models
  spots: readonly PieceSpot[]
  view: PublicView
  colour: Colour
  pale: boolean
}) {
  const { ship, corsair } = offered(view, colour, spots)
  return (
    <>
      {ship.length > 0 && <Instances model={models.get('ship')} items={ship} ghost={pale} />}
      {/* The marks say where it may go: a fleet of pale corsairs would hide the sea. */}
      {corsair.length > 0 && !pale && <Instances model={models.get('corsair')} items={corsair} />}
    </>
  )
}

function Ghost({ view, models, colour, pale, whole }: Ghost3DProps) {
  return (
    <>
      <Ghosts {...{ view, models, colour }} spots={pale} pale />
      <Ghosts {...{ view, models, colour }} spots={whole} pale={false} />
    </>
  )
}

/** The rim is a hexagon whose near and far sides are closer than the slanted ones. */
const SIDE = 6.16
const STAGES: Record<'small' | 'large', Stage3D> = {
  small: {
    sea: 'sea_mareas_small',
    rim: 'frame_mareas_small',
    corners: rim(7.98),
    light: 1.48,
    aside: {
      candle: { x: 1.2, z: -0.4 },
      flame: { x: 1.2, z: -0.4 },
      coins: { x: 0.5, z: 0.2 },
      map: { x: -0.7, z: -0.2 },
      nuts: { x: -3, z: 0 },
      dicecup: { x: 0.9, z: 0 },
    },
  },
  large: {
    sea: 'sea_mareas_large',
    rim: 'frame_mareas_large',
    corners: rim(9.71),
    light: 1.8,
    aside: {
      candle: { x: 3, z: -0.6 },
      flame: { x: 3, z: -0.6 },
      coins: { x: 2, z: 0.6 },
      map: { x: -2.4, z: -0.4 },
      nuts: { x: -4.8, z: 0 },
      tankard: { x: 1.7, z: 0 },
      dicecup: { x: 2.7, z: 0 },
    },
  },
}

/** Its six corners, from that of the right end. All angles are those of a regular hexagon. */
function rim(end: number) {
  const x = end - SIDE / Math.sqrt(3)
  return [
    { x: end, z: 0 },
    { x, z: SIDE },
    { x: -x, z: SIDE },
    { x: -end, z: 0 },
    { x: -x, z: -SIDE },
    { x, z: -SIDE },
  ]
}

export const scene: Scene3D = {
  Layer,
  Ghost,
  stage: ({ hexes }) => (hexes.length === 58 ? STAGES.large : STAGES.small),
}
