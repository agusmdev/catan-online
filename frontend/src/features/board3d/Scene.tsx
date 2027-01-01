import {
  useContext,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useSyncExternalStore,
} from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { PlaneGeometry, PerspectiveCamera, type BufferGeometry, type Material } from 'three'
import {
  isExpansionTarget,
  isTaken,
  pieceName,
  placingOf,
  sameTarget,
  type BoardTarget,
  type ExpansionTarget,
} from '@/features/board/aim'
import { placeKey } from '@/features/board/geometry'
import { hasBaseExtras } from '@/features/expansions/registry'
import type { Board, Colour, Hex, PublicView } from '@/lib/engine/contract'
import type { TableCamera } from './camera'
import { Instances, type Item } from './Instances'
import type { Level } from './level'
import type { Lifts } from './lift'
import { glow, goldMark, inkMark, rimWidth } from './materials'
import { MARKS } from './marks'
import { outlinePixel } from './outline'
import type { Model, Models } from './models'
import { Motion } from './motion/Motion'
import type { Show } from './motion/Show'
import { PaceContext } from './pace'
import { Rimmed } from './Rimmed'
import { Room } from './Room'
import { letGo, shared, shareShine } from './shared'
import { terrainNodes } from './terrain'
import { Sails, Tokens } from './Tokens'
import { harbourNode, HEX_WIDTH, worldOf, type World } from './world'

export interface SceneProps {
  view: PublicView
  targets: readonly BoardTarget[]
  quiet: readonly BoardTarget[]
  selection: BoardTarget | null
  pending: BoardTarget | null
  /** The offered place under the mouse, by `placeKey`. */
  aimed: string
  /** Who chooses. */
  colour: Colour
  camera: TableCamera
  models: Models
  lifts: Lifts
  /** What moves over the table: motion/. */
  show: Show
  level: Level
  isNight: boolean
  /** The walls of the hall are there. */
  onHall?: () => void
}

/** Up to this many roads also get a gold mark: a few pale pieces are easy to miss. More would be a net. */
const FEW = 12
/** While the robber is in the player's hand it is above its place. */
const RAISED = 0.12
/** A hexagon that produces nothing, because of the robber or of an expansion. */
const BLOCKED = 0.58

/** Everything on the table. Each part changes only what differs, and draws only when it does. */
export function Scene(props: SceneProps) {
  const { view, targets, quiet, selection, pending, aimed, colour } = props
  const { camera, models, lifts, show, level, isNight } = props
  useSyncExternalStore(models.subscribe, models.getVersion, models.getVersion)
  const world = worldOf(view.board)
  const OwnLayer = models.own?.Layer
  // The board is another object after each update, and the room is not laid again for that.
  const isLaid = !!models.own
  const frame = view.board.hexes.length
  const stage = useMemo(
    () => models.own?.stage?.(view.board) ?? null,
    // eslint-disable-next-line react-hooks/exhaustive-deps -- a frame has its number of hexes
    [models, isLaid, frame]
  )
  // An expansion without a robber has one in its views all the same, and nobody sees him.
  const robber = hasBaseExtras(view) ? view.robber : null
  return (
    <>
      <Eye camera={camera} />
      <Painter models={models} />
      <Room {...{ isNight, level, models, stage }} onHall={props.onHall} />
      <Island {...{ view, robber }} models={models} lifts={lifts} chosen={pending ?? selection} />
      <Tokens board={view.board} robber={robber} {...{ models, camera, lifts }} />
      <Sails board={view.board} models={models} camera={camera} isNight={isNight} />
      <Pieces {...{ view, robber, models, lifts, targets, selection, pending, isNight, camera }} />
      {OwnLayer && (
        <OwnLayer
          {...{ view, models, lifts, camera, level, isNight }}
          placing={placingOf(targets, pending)}
        />
      )}
      <Motion {...{ show, view, models, lifts, camera, level, isNight }} />
      <Offers {...{ view, world, targets, quiet, selection, pending, aimed, colour, models }} />
    </>
  )
}

/** The one that draws: see pace.ts. A `useFrame` with a priority takes that over from the canvas. */
function Painter({ models }: { models: Models }) {
  const pace = useContext(PaceContext)
  const get = useThree(state => state.get)
  useLayoutEffect(() => {
    pace.open()
    models.sendWith(textures => pace.send(get().gl, textures))
    pace.prepare(get())
    const stop = pace.onFrame(() => {
      if (shareShine(get().gl, get().scene)) stop()
    })
    return () => {
      stop()
      models.sendWith(null)
      pace.close()
      letGo()
    }
  }, [pace, get, models])
  useFrame(state => pace.draw(state), 1)
  return null
}

/** Copies the camera of the table before each frame, and asks for a frame when it moves. */
function Eye({ camera }: Pick<SceneProps, 'camera'>) {
  const invalidate = useThree(state => state.invalidate)
  useEffect(() => camera.onMove(() => invalidate()), [camera, invalidate])
  useFrame(({ camera: eye }) => {
    if (!(eye instanceof PerspectiveCamera)) return
    const { width, height, fov, shift, position, target } = camera.lens()
    eye.fov = fov
    eye.aspect = width / height
    eye.near = 1
    eye.far = 160
    eye.position.set(...position)
    eye.lookAt(...target)
    outlinePixel.value = 2 / height
    eye.setViewOffset(width, height, shift.x, shift.y, width, height)
  }, -1)
  return null
}

function terrainItems(
  board: Board,
  dim: readonly string[],
  own: string,
  taken: string
): Map<string, Item[]> {
  const groups = new Map<string, Item[]>()
  const { hexSpots } = worldOf(board)
  const ownNodes = own.split(',')
  const cleared = taken.split(',').map(Number)
  terrainNodes(board).forEach((usual, hex) => {
    const node = ownNodes[hex] || usual
    if (!node) return
    const item = {
      key: `hex-${hex}`,
      ...hexSpots[hex],
      shade: dim.includes(String(hex)) ? BLOCKED : 1,
      cleared: cleared[hex],
    }
    groups.set(node, [...(groups.get(node) ?? []), item])
  })
  return groups
}

interface IslandProps {
  view: PublicView
  robber: Hex | null
  models: Models
  lifts: Lifts
  chosen: BoardTarget | null
}

function Island({ view, robber, models, lifts, chosen }: IslandProps) {
  const { board } = view
  // As one text, which stays the same from view to view.
  const own = board.hexes.map((_, hex) => models.own?.land?.(view, hex) ?? '').join()
  const dim = board.hexes
    .flatMap((_, hex) => (hex === robber || models.own?.isDim?.(view, hex) ? hex : []))
    .join()
  const spot = chosen && isExpansionTarget(chosen) ? spotOf(chosen) : null
  const taken = board.hexes.map((_, hex) => models.own?.cleared?.(view, hex, spot) ?? 0).join()
  const terrains = useMemo(
    () => [...terrainItems(board, dim.split(','), own, taken)],
    [board, dim, own, taken]
  )
  const { edgeSpots, harbourSpot, harbourTurn } = worldOf(board)
  const harbours = useMemo(() => {
    const groups = new Map<string, Item[]>()
    for (const port of board.ports) {
      const node = harbourNode(port)
      const item = {
        key: `port-${port.edge}`,
        ...harbourSpot(port.edge),
        turn: harbourTurn(port.edge),
      }
      groups.set(node, [...(groups.get(node) ?? []), item])
    }
    return [...groups]
  }, [board, harbourSpot, harbourTurn])
  // From the ship to both corners of its edge: those are the two that trade there.
  const piers = useMemo(
    () =>
      board.ports.flatMap(({ edge }) => {
        const ship = harbourSpot(edge)
        return edgeSpots[edge].ends.map((end, side): Item => {
          const from = { x: end.x + (ship.x - end.x) * 0.12, z: end.z + (ship.z - end.z) * 0.12 }
          const to = { x: end.x + (ship.x - end.x) * 0.66, z: end.z + (ship.z - end.z) * 0.66 }
          return {
            key: `pier-${edge}-${side}`,
            x: (from.x + to.x) / 2,
            z: (from.z + to.z) / 2,
            y: -0.06,
            turn: -Math.atan2(to.z - from.z, to.x - from.x),
          }
        })
      }),
    [board, edgeSpots, harbourSpot]
  )
  return (
    <>
      {[...terrains, ...harbours].map(([node, items]) => (
        <Instances key={node} model={models.get(node)} items={items} lifts={lifts} />
      ))}
      {/* The finished harbours bring gangways of their own. */}
      {!models.get('port_any')?.isFinished && (
        <Instances model={models.get('pier')} items={piers} />
      )}
    </>
  )
}

/** The edge of `Rimmed` in CSS pixels, at least, and in the measures of the table when it is close. */
const RIM = { pixels: 1.8, units: 0.014 }
/** The pieces of the base game: their models are asked for before the first one is built. */
const USUAL = ['road', 'settlement', 'city']

type PiecesProps = Pick<
  SceneProps,
  'view' | 'models' | 'lifts' | 'targets' | 'selection' | 'pending' | 'isNight' | 'camera'
> & { robber: Hex | null }

function Pieces(props: PiecesProps) {
  const { view, robber, models, lifts, targets, selection, pending, isNight, camera } = props
  const invalidate = useThree(state => state.invalidate)
  const { roads, buildings, players } = view
  const { map, hexSpots, cornerSpots, edgeSpots, robberSpot } = worldOf(view.board)
  const { own } = models
  const placed = useMemo(() => {
    const groups = new Map<string, Item[]>(USUAL.map(node => [node, []]))
    const add = (own: string | null | undefined, usual: string, seat: number, item: Item) => {
      // An expansion may have pieces of a seat that is no player. Only it can draw them.
      const colour = players.at(seat)?.colour
      const node = own ?? (colour && usual)
      if (node) groups.set(node, [...(groups.get(node) ?? []), { ...item, colour }])
    }
    // A settlement gives way to the mark of what may be built in its place.
    const replaced = new Set(
      [...targets, ...(pending ? [pending] : [])].flatMap(target =>
        target.as === 'city' ||
        (isExpansionTarget(target) &&
          target.at === 'corner' &&
          own?.replaces?.(pieceName(target.as)))
          ? target.id
          : []
      )
    )
    for (const { edge } of map.edges) {
      const seat = roads[edge]
      if (seat === null) continue
      const { x, z, turn } = edgeSpots[edge]
      add(own?.road?.(view, edge), 'road', seat, { key: `edge-${edge}`, x, z, turn })
    }
    for (const { corner } of map.corners) {
      const building = buildings[corner]
      if (!building || replaced.has(corner)) continue
      const item = { key: `corner-${corner}`, ...cornerSpots[corner] }
      add(own?.building?.(view, corner), building.piece, building.seat, item)
    }
    return [...groups]
  }, [view, own, roads, buildings, players, targets, pending, map, cornerSpots, edgeSpots])
  // After every change: a piece of a kind that was not there brings its material with it.
  useEffect(() => {
    if (models.lightLantern(isNight)) invalidate()
  })
  useFrame(({ size }) => {
    const spot = robber === null ? hexSpots[hexSpots.length >> 1] : robberSpot(robber)
    const width = Math.max(RIM.pixels, (camera.toScreen(spot).w / HEX_WIDTH) * RIM.units)
    rimWidth.value.set((2 * width) / size.width, (2 * width) / size.height)
  })
  const isLeaving = (selection ?? pending)?.as === 'robber'
  const thief = useMemo(
    (): Item[] => (robber === null ? [] : [{ key: 'robber', ...robberSpot(robber), shade: 1.4 }]),
    [robber, robberSpot]
  )
  const lantern = useMemo(
    (): Item[] => (robber === null ? [] : [{ key: 'robber', ...robberSpot(robber), y: 0.012 }]),
    [robber, robberSpot]
  )
  return (
    <>
      {placed.map(([node, items]) => (
        <Instances key={node} model={models.get(node)} items={items} lifts={lifts} />
      ))}
      {/* A dark figure on dark rock: the light of its lantern says where it is. */}
      <Instances
        model={isNight ? LANTERN.night : LANTERN.day}
        items={lantern}
        lifts={lifts}
        isSign
      />
      {/* It turns pale while the player chooses where it goes next. */}
      <Rimmed model={models.get('robber')} items={thief} lifts={lifts} ghost={isLeaving} />
    </>
  )
}

const markItem = ({ edgeSpots, placeSpot }: World, target: BoardTarget): Item => {
  const key = `mark-${placeKey(target)}`
  // Around what stands there: a city is wider than the mark of an empty corner.
  const scale = target.at !== 'hex' && isTaken(target) ? 1.5 : 1
  if (target.at !== 'edge') return { key, ...placeSpot(target), y: 0.012, scale }
  const { x, z, turn } = edgeSpots[target.id]
  return { key, x, z, turn, y: 0.012, scale }
}

function pieceItem(world: World, target: BoardTarget, colour: Colour): Item {
  const { cornerSpots, edgeSpots, robberSpot } = world
  const key = `offer-${placeKey(target)}`
  if (target.at === 'hex') return { key, ...robberSpot(target.id), y: RAISED }
  if (target.at === 'corner') return { key, ...cornerSpots[target.id], colour }
  const { x, z, turn } = edgeSpots[target.id]
  return { key, x, z, turn, colour }
}

type OffersProps = Pick<
  SceneProps,
  'view' | 'targets' | 'quiet' | 'selection' | 'pending' | 'aimed' | 'colour' | 'models'
> & { world: World }
const PIECES = ['road', 'settlement', 'city', 'robber'] as const

/** Pale pieces where they may go, the whole piece under the mouse, a gold mark on the choice. */
function Offers(props: OffersProps) {
  const { view, world, targets, quiet, selection, pending, aimed, colour, models } = props
  const chosen = pending ?? selection
  const { pale, whole, marks } = useMemo(() => {
    const isWhole = (target: BoardTarget) =>
      sameTarget(target, chosen) || (target.at !== 'hex' && placeKey(target) === aimed)
    const offered: BoardTarget[] = targets.filter(target => target.at !== 'hex')
    const pieces = [...targets, ...quiet].filter(isWhole)
    if (chosen && !pieces.some(target => sameTarget(target, chosen))) pieces.push(chosen)
    const marked: BoardTarget[] = targets.filter(target => target.at === 'hex')
    // On a phone a pale house is a few pixels, so a corner always has its mark.
    marked.push(
      ...offered.filter(
        target => target.at === 'corner' || offered.length <= FEW || isTaken(target)
      )
    )
    // The piece the robber leaves for stands beside the number, and the mark goes around its foot.
    if (chosen && !marked.some(target => sameTarget(target, chosen))) marked.push(chosen)
    return { pale: offered.filter(target => !isWhole(target)), whole: pieces, marks: marked }
  }, [targets, quiet, chosen, aimed])

  const OwnGhost = models.own?.Ghost
  const ownPale = pale.filter(isExpansionTarget)
  const ownWhole = whole.filter(isExpansionTarget)
  return (
    <>
      {OwnGhost && ownPale.length + ownWhole.length > 0 && (
        <OwnGhost
          view={view}
          models={models}
          colour={colour}
          pale={ownPale.map(spotOf)}
          whole={ownWhole.map(spotOf)}
        />
      )}
      {PIECES.map(piece => (
        <OfferedPieces
          key={piece}
          world={world}
          model={models.get(piece)}
          pale={pale.filter(({ as }) => as === piece)}
          whole={whole.filter(({ as }) => as === piece)}
          colour={colour}
        />
      ))}
      {(['corner', 'edge', 'hex'] as const).map(at => (
        <Marks key={at} world={world} at={at} targets={marks.filter(target => target.at === at)} />
      ))}
      {chosen && <Choice world={world} target={chosen} isPending={pending !== null} />}
    </>
  )
}

const spotOf = ({ at, id, as }: ExpansionTarget) => ({ at, id, piece: pieceName(as) })

interface OfferedPiecesProps {
  world: World
  model: Model | null
  pale: BoardTarget[]
  whole: BoardTarget[]
  colour: Colour
}

function OfferedPieces({ world, model, pale, whole, colour }: OfferedPiecesProps) {
  return (
    <>
      {pale.length > 0 && (
        <Instances
          model={model}
          items={pale.map(target => pieceItem(world, target, colour))}
          ghost
        />
      )}
      {whole.length > 0 && (
        <Instances model={model} items={whole.map(target => pieceItem(world, target, colour))} />
      )}
    </>
  )
}

const flat = (geometry: BufferGeometry, material: Material): Model => ({
  parts: [{ geometry, material, isPlayer: false }],
  isFinished: false,
})
const POOL = shared(new PlaneGeometry(1.1, 1.1).rotateX(-Math.PI / 2))
/** By day it only hints at where the robber stands. */
const LANTERN = { day: flat(POOL, glow(0.75)), night: flat(POOL, glow(1)) }
const MARK_MODELS = {
  corner: { gold: flat(MARKS.corner.gold, goldMark), ink: flat(MARKS.corner.ink, inkMark) },
  edge: { gold: flat(MARKS.edge.gold, goldMark), ink: flat(MARKS.edge.ink, inkMark) },
  hex: { gold: flat(MARKS.hex.gold, goldMark), ink: flat(MARKS.hex.ink, inkMark) },
}

interface MarksProps {
  world: World
  at: BoardTarget['at']
  targets: BoardTarget[]
}
function Marks({ world, at, targets }: MarksProps) {
  if (targets.length === 0) return null
  const items = targets.map(target => markItem(world, target))
  return (
    <>
      <Instances model={MARK_MODELS[at].ink} items={items} isSign />
      <Instances model={MARK_MODELS[at].gold} items={items.map(raise)} isSign />
    </>
  )
}
const raise = (item: Item): Item => ({ ...item, y: (item.y ?? 0) + 0.006 })

/** The chosen place. While its move is on its way, the mark breathes. */
function Choice({
  world,
  target,
  isPending,
}: {
  world: World
  target: BoardTarget
  isPending: boolean
}) {
  const invalidate = useThree(state => state.invalidate)
  const start = useRef(0)
  const isStill = useMemo(() => matchMedia('(prefers-reduced-motion: reduce)').matches, [])
  const isRobber = target.as === 'robber'
  const mark = MARKS[isRobber ? 'robber' : target.at]
  const {
    x,
    z,
    y,
    turn,
    scale = 1,
  } = isRobber
    ? { ...markItem(world, target), ...world.robberSpot(target.id) }
    : markItem(world, target)
  const group = useRef<{ scale: { setScalar: (scale: number) => void } }>(null)
  useFrame(({ clock }) => {
    if (!isPending || isStill) return group.current?.scale.setScalar(1.12 * scale)
    if (!start.current) start.current = clock.elapsedTime
    const beat = Math.sin((clock.elapsedTime - start.current) * 4)
    group.current?.scale.setScalar((1.12 + beat * 0.08) * scale)
    invalidate()
  })
  return (
    <group ref={group as never} position={[x, (y ?? 0) + 0.02, z]} rotation-y={turn ?? 0}>
      <mesh geometry={mark.ink} material={inkMark} dispose={null} />
      <mesh geometry={mark.gold} material={goldMark} position-y={0.008} dispose={null} />
    </group>
  )
}
