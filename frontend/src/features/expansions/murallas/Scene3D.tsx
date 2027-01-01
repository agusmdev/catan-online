/**
 * Murallas on the 3D board: its models, at the places of places3d.ts. Only its games download this:
 * import nothing of it but through `Layer3D.load` of the expansion.
 */
import { useMemo, useState } from 'react'
import {
  AdditiveBlending,
  MeshBasicMaterial,
  PlaneGeometry,
  RingGeometry,
  type BufferGeometry,
} from 'three'
import { merge, shape } from '@/features/board3d/build'
import { Instances, type Item } from '@/features/board3d/Instances'
import type { Model, Models } from '@/features/board3d/models'
import { addOutlines, BIT } from '@/features/board3d/outline'
import outlines from '@/features/board3d/outlines-murallas.json'
import { Rimmed } from '@/features/board3d/Rimmed'
import { shared } from '@/features/board3d/shared'
import { worldOf } from '@/features/board3d/world'
import type { PublicView, Seat } from '@/lib/engine/contract'
import type { Ghost3DProps, Layer3DProps, PieceSpot, Scene3D } from '../parts'
import { citiesOf, isHome, murallasOf, namedOf, siegeOf } from './facts'
import {
  bannerKey,
  attackIn,
  changedBanners,
  isSeen,
  RAID,
  useMovements,
  WAVE,
} from './movements3d'
import { offeredRank } from './pieces'
import { FROM } from './places'
import {
  bannerStand,
  clearedOf,
  CLEARINGS,
  landmarkStand,
  pennantStand,
  quarterStand,
  raidStand,
  trackStand,
} from './places3d'

addOutlines(outlines, {
  // Of a kind of their own, so that their line shows on the city behind them.
  banner_1: BIT.rider,
  banner_2: BIT.rider,
  banner_3: BIT.rider,
  ruin: BIT.house,
})

/** What is closed in a ruin is dark, as burnt out: no light, and hardly a colour. */
const CLOSED = 0.3

/** As dark as the wood under it, so it needs the pale edge of the robber. */
const RIMMED = new Set(['raid'])

type Groups = Map<string, Item[]>
const put = (groups: Groups, node: string, item: Item) => {
  const items = groups.get(node)
  if (items) items.push(item)
  else groups.set(node, [item])
}

const chooserOf = ({ phase }: PublicView): Seat | null =>
  'turn' in phase ? phase.turn.active : null

const colourOf = (view: PublicView, seat: Seat) => view.players[seat].colour

/** Everything that stands on the table, by its model. */
function laid(view: PublicView, models: Models): Groups {
  const groups: Groups = new Map()
  const all = murallasOf(view)
  if (!all) return groups
  const { cornerSpots } = worldOf(view.board)
  for (const { corner, isRuin, hasWall, quarters, landmark } of citiesOf(view)) {
    const shade = isRuin ? CLOSED : 1
    if (hasWall) put(groups, 'wall', { key: `wall-${corner}`, ...cornerSpots[corner] })
    for (const quarter of quarters) {
      const stand = quarterStand(view, models, corner, quarter)
      put(groups, `quarter_${quarter}`, { key: `${quarter}-${corner}`, ...stand, shade })
    }
    if (landmark) {
      const stand = landmarkStand(view, corner, isRuin)
      put(groups, `landmark_${landmark}`, { key: `landmark-${landmark}`, ...stand, shade })
    }
  }
  put(groups, 'raid_track', { key: 'raid-track', ...trackStand(view) })
  if (!isHome(all)) put(groups, 'raid', { key: RAID, ...raidStand(view, all.raid.day) })
  const target = namedOf(view)
  if (target !== null) {
    const stand = pennantStand(view, target)
    put(groups, 'raid_pennant', { key: 'raid-pennant', ...stand })
  }
  return groups
}

/** The banners, and pale the one whose next place is being chosen. */
function bannersOn(
  view: PublicView,
  models: Models,
  placing: string | null,
  gone: PublicView | null
) {
  const [still, leaving]: [Groups, Groups] = [new Map(), new Map()]
  const chooser = chooserOf(view)
  const old = gone ? changedBanners(gone, view).gone : []
  for (const banner of [...(murallasOf(view)?.banners ?? []), ...old]) {
    const { hex, seat, rank } = banner
    const stand = bannerStand(view, models, banner)
    const item = { key: bannerKey(banner), ...stand, colour: colourOf(view, seat) }
    const isLeaving = placing === FROM + hex && seat === chooser
    put(isLeaving ? leaving : still, `banner_${rank}`, item)
  }
  return { still, leaving }
}

// ---- Signs on the ground ----

const RED = '#b3271b'
const PALE = '#fff0d0'
const ring = (inner: number, outer: number, colour: string, sides = 28) =>
  shape(new RingGeometry(inner, outer, sides).rotateX(-Math.PI / 2), colour)

/** Around the city that the raid has named. */
const namedRing = () =>
  merge([ring(0.35, 0.368, PALE), ring(0.368, 0.44, RED), ring(0.44, 0.462, PALE)])

/** Dashes along the borders of a land whose banners count, between its roads and its trees. */
const groundLine = () =>
  merge(
    Array.from({ length: 6 }, (_, side) =>
      [-0.27, 0, 0.27].map(along =>
        shape(
          new PlaneGeometry(0.045, 0.16)
            .rotateX(-Math.PI / 2)
            .translate(0.775, 0, along)
            .rotateY((side * Math.PI) / 3),
          RED
        )
      )
    ).flat()
  )

const paint = shared(new MeshBasicMaterial({ vertexColors: true, toneMapped: false }))
const flat = (geometry: BufferGeometry, material = paint): Model => ({
  parts: [{ geometry: shared(geometry), material, isPlayer: false }],
  isFinished: false,
})
const NAMED = flat(namedRing())
const GROUND = flat(groundLine())

/** A ring of light that runs out from the city: gold where it held, red where it fell. */
const light = (colour: string) =>
  flat(
    ring(0.36, 0.5, colour),
    shared(
      new MeshBasicMaterial({
        vertexColors: true,
        toneMapped: false,
        transparent: true,
        blending: AdditiveBlending,
        depthWrite: false,
      })
    )
  )
const WAVES = { held: light('#ffb84a'), fell: light('#ff3c1e') }

/** The named city in a ring, and its ground, where banners count. */
function Siege({ view, isNight }: Pick<Layer3DProps, 'view' | 'isNight'>) {
  const { ring, ground } = useMemo(() => {
    const siege = siegeOf(view)
    if (!siege) return { ring: [], ground: [] }
    const { cornerSpots, hexSpots } = worldOf(view.board)
    const shade = isNight ? 0.72 : 1
    return {
      ring: [{ key: 'raid-ring', ...cornerSpots[siege.city.corner], y: 0.036, shade }],
      ground: siege.ground.map(hex => ({
        key: `raid-ground-${hex}`,
        ...hexSpots[hex],
        y: 0.034,
        shade,
      })),
    }
  }, [view, isNight])
  return (
    <>
      <Instances model={NAMED} items={ring} isSign />
      <Instances model={GROUND} items={ground} isSign />
    </>
  )
}

// ---- The layer ----

function Models3D({
  groups,
  models,
  lifts,
  ghost = false,
}: Pick<Ghost3DProps, 'models'> &
  Partial<Pick<Layer3DProps, 'lifts'>> & { groups: Groups; ghost?: boolean }) {
  return [...groups].map(([node, items]) => {
    const props = { model: models.get(node), items, lifts, ghost }
    return RIMMED.has(node) ? (
      <Rimmed key={node} {...props} isAngular />
    ) : (
      <Instances key={node} {...props} />
    )
  })
}

function Layer({ view, models, lifts, placing, isNight }: Layer3DProps) {
  // The state before this one: what went away with it is drawn until it has fallen, if that is seen.
  const [shown, setShown] = useState<{ view: PublicView; before: PublicView | null }>({
    view,
    before: null,
  })
  if (shown.view !== view) {
    setShown({ view, before: isSeen(shown.view, view, models) ? shown.view : null })
  }
  const { before } = shown
  const things = useMemo(() => laid(view, models), [view, models])
  const { still, leaving } = useMemo(
    () => bannersOn(view, models, placing, before),
    [view, models, placing, before]
  )
  const wave = useMemo(() => {
    const struck = before && attackIn(before, view)
    if (!struck) return null
    const { cornerSpots } = worldOf(view.board)
    const item: Item = { key: WAVE, ...cornerSpots[struck.corner], y: 0.1 }
    return { model: struck.held ? WAVES.held : WAVES.fell, items: [item] }
  }, [before, view])
  useMovements(view, models, lifts, placing, chooserOf(view))
  return (
    <>
      <Siege view={view} isNight={isNight} />
      <Models3D groups={things} models={models} lifts={lifts} />
      <Models3D groups={still} models={models} lifts={lifts} />
      <Models3D groups={leaving} models={models} ghost />
      {wave && <Instances {...wave} lifts={lifts} isSign />}
    </>
  )
}

// ---- While a place is chosen ----

/** The banner on a land where it may go. Nothing for a step that only chooses a land. */
function offered(
  view: PublicView,
  models: Models,
  colour: Ghost3DProps['colour'],
  spots: readonly PieceSpot[]
) {
  const seat = view.players.findIndex(player => player.colour === colour)
  const groups: Groups = new Map()
  for (const { piece, id } of spots) {
    const rank = offeredRank(view, piece, seat, id)
    if (rank === null) continue
    const stand = bannerStand(view, models, { hex: id, seat, rank })
    put(groups, `banner_${rank}`, { key: `offer-${id}`, ...stand, colour })
  }
  return groups
}

function Ghost({ view, models, colour, pale, whole }: Ghost3DProps) {
  return (
    <>
      <Models3D groups={offered(view, models, colour, pale)} models={models} ghost />
      <Models3D groups={offered(view, models, colour, whole)} models={models} />
    </>
  )
}

export const scene: Scene3D = {
  Layer,
  Ghost,
  building: (view, corner) => (murallasOf(view)?.ruins.includes(corner) ? 'ruin' : null),
  clearings: CLEARINGS,
  cleared(view, hex, chosen) {
    const seat = chooserOf(view)
    const isOffered = chosen?.at === 'hex' && chosen.id === hex && seat !== null
    const rank = isOffered ? offeredRank(view, chosen.piece, seat, hex) : null
    return clearedOf(view, hex, rank === null ? null : seat)
  },
}
