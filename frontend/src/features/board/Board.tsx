import {
  useEffect,
  useEffectEvent,
  useImperativeHandle,
  useLayoutEffect,
  useRef,
  useState,
  useSyncExternalStore,
  type ReactNode,
  type Ref,
} from 'react'
import { hasBaseExtras, partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import type { Show } from '@/features/board3d/motion/Show'
import type { View } from '@/lib/engine/contract'
import { boardPreload, expansionPreload, gamePreload, sprite, type Density } from '@/lib/art'
import { cn } from '@/lib/utils'
import { BoardDescription } from './BoardDescription'
import { Camera, pageBounds, type Insets } from './camera'
import {
  islandBounds,
  islandParts,
  SMALL,
  layoutOf,
  placeKey,
  type Bounds,
  type Place,
  type Point,
} from './geometry'
import { toolsOver } from './room'
import { attachGestures, type PointerKind } from './gestures'
import { Blocked, Buildings, Piers, Roads, Robber, Shields, Ships, Tiles } from './layers'
import { Sprite } from './Sprite'
import { HexMarks, Targets } from './Targets'
import { aimAt, clearWidth, placingOf, type BoardTarget } from './aim'
import { focusByArrow } from './arrows'
import { ZoomControls } from './ZoomControls'

/** What an animation needs to find things. Get it with `ref`. */
export interface BoardHandle {
  /**
   * Where a place is now, in viewport pixels like `getBoundingClientRect`, with the width of a
   * hexagon there. For things that fly between a panel and the board.
   */
  locate: (place: Place | 'robber') => Point & { w: number }
  /** The element of a piece on the board, with its shadow, or null while there is none. */
  piece: (place: Place | 'robber') => HTMLElement | null
  /** Calls back after each change of the camera. Returns the function that stops it. */
  onMove: (listener: () => void) => () => void
  /** Pans, only if needed, until the place is in the part that no panel covers. */
  reveal: (place: Place) => void
  showAll: () => void
  /** Only the 3D table: it plays what happens itself, and has no elements for its pieces. */
  show?: Show
}

export interface BoardProps {
  /** The position to draw. */
  view: View
  /** The places the player may choose now. Nothing else on the board reacts. */
  targets?: readonly BoardTarget[]
  /**
   * More places that react to a tap and light up under the mouse, but are not marked. For what the
   * player could do without having asked for it. Only for the eye: offer the same in a panel.
   */
  quiet?: readonly BoardTarget[]
  /** The chosen target: its piece shows on the board until the move is confirmed. */
  selection?: BoardTarget | null
  /**
   * The player pointed at a target. It is a choice, not a move: a tap can be a finger's width
   * off, so ask for confirmation before you send anything.
   */
  onPick?: (target: BoardTarget) => void
  /** The mouse is on this target now, or on none. A finger never aims before it picks. */
  onAim?: (target: BoardTarget | null) => void
  /** A piece whose move is on its way: it stands in its place and breathes. */
  pending?: BoardTarget | null
  /**
   * The game begins now, for who sees it for the first time: the 3D table shows the hall from a chair
   * and rises, if it can start before this `performance.now()`. Null: no such shot.
   */
  opensBefore?: number | null
  /** Room that panels cover at each side. The island is centred in the rest. */
  insets?: Insets
  /**
   * Drawn above the pieces and moved with the board. Place it with `boardStyle(point)` from
   * ./Sprite.
   */
  children?: ReactNode
  /** The board fills its parent, which needs a height. */
  className?: string
  ref?: Ref<BoardHandle>
}

const NO_TARGETS: readonly BoardTarget[] = []
const NO_INSETS: Insets = {}
/** A little more than a finger, so that the next tap is easy. */
const CLEAR = 1.1

/** Fetches and decodes an image. Settles when it can be painted at once, or cannot be had. */
function load(url: string): Promise<void> {
  const image = new Image()
  image.src = url
  return image.decode().catch(() => undefined)
}

/** Draws any position of the game from the art sprites, and lets the player choose a place on it. */
export function Board({
  view,
  targets = NO_TARGETS,
  quiet = NO_TARGETS,
  selection = null,
  onPick,
  onAim: onAimed,
  pending = null,
  insets = NO_INSETS,
  children,
  className,
  ref,
}: BoardProps) {
  const { board, robber, buildings, roads, players, longest_road: longestRoad } = view.public
  const island = layoutOf(board)
  const { placePoint, robberPoint } = island
  const isLarge = island !== SMALL
  const parts = view.public.expansion && partsOf(view.public.expansion)
  const { Layer, flat } = parts ?? {}
  const art = flat?.art
  const hasRobber = hasBaseExtras(view.public)
  const pageName = flat?.page?.(board) ?? (isLarge ? 'board/page-large' : 'board/page')
  const region = useRef<HTMLElement>(null)
  const frame = useRef<HTMLDivElement>(null)
  const world = useRef<HTMLDivElement>(null)
  const [camera] = useState(() => new Camera())
  // Unknown until the board has a size: painting before that would load files of both sizes.
  const wanted = useSyncExternalStore(
    camera.subscribe,
    () => camera.getStatus().density,
    () => null
  )
  // A background is blank while it loads, so the old files stay until the sharper ones are ready.
  const [ready, setReady] = useState<Density | null>(null)
  const density = ready ?? wanted
  const { top, right, bottom, left, things } = insets

  useLayoutEffect(() => (world.current ? camera.attach(world.current) : undefined), [camera])

  useLayoutEffect(() => {
    const element = frame.current
    if (!element) return
    const bounds = islandBounds(board)
    const parts = islandParts(board)
    let last: Bounds[] = []
    const tools = () => {
      if (things && camera.getStatus().fitted) last = toolsOver(element)
      return last
    }
    const measure = () =>
      camera.layout(
        { width: element.clientWidth, height: element.clientHeight },
        // The buttons are not where they are at rest while the player is close.
        { top, right, bottom, left, things: [...(things ?? []), ...tools()] },
        bounds,
        parts,
        pageBounds(pageName)
      )
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    return () => observer.disconnect()
  }, [camera, board, pageName, top, right, bottom, left, things])

  useEffect(() => {
    const all = [...targets, ...quiet]
    camera.allow(Math.max(0, ...all.map(target => clearWidth(island, all, target))) * CLEAR)
  }, [camera, island, targets, quiet])

  useEffect(() => {
    if (!wanted) return
    let stale = false
    const files = boardPreload(wanted, pageName.endsWith('-large'), art)
    if (art) files.push(...expansionPreload(art, wanted))
    void Promise.all(files.map(load)).then(() => {
      if (stale) return
      setReady(wanted)
      // What the game shows soon after the board, such as cards and dice.
      gamePreload(wanted).forEach(load)
    })
    return () => {
      stale = true
    }
  }, [wanted, pageName, art])

  // The choice is made or given up: back to where the player was looking.
  useEffect(() => {
    if (!selection) camera.comeBack()
  }, [camera, selection])

  const onTap = useEffectEvent((at: Point, kind: PointerKind) => {
    const { w } = camera.toScreen(at)
    const all = [...targets, ...quiet]
    const target = aimAt(island, all, camera.toBoard(at), w)
    if (!target) return false
    onPick?.(target)
    // Neighbours within a finger: the nearest one is chosen, and the board comes closer around
    // it, so a second tap can correct the first with room to spare.
    const clear = clearWidth(island, all, target)
    if (kind === 'touch' && w < clear) camera.approach(placePoint(target), clear * CLEAR)
    return true
  })
  const onChoose = useEffectEvent((key: string) => {
    const target = targets.find(offered => placeKey(offered) === key)
    if (target) onPick?.(target)
  })
  const aimed = useRef('')
  const onAim = useEffectEvent((at: Point | null, kind: PointerKind) => {
    const target =
      at && aimAt(island, [...targets, ...quiet], camera.toBoard(at), camera.toScreen(at).w)
    const key = target ? placeKey(target) : ''
    if (frame.current) frame.current.style.cursor = target ? 'pointer' : ''
    if (key === aimed.current) return
    aimed.current = key
    if (kind === 'mouse') onAimed?.(target)
    for (const mark of world.current?.querySelectorAll<HTMLElement>('[data-mark]') ?? []) {
      mark.toggleAttribute('data-aimed', mark.dataset.mark === key)
    }
  })
  useEffect(() => {
    if (!region.current || !frame.current) return
    return attachGestures(region.current, frame.current, camera, {
      tap: (at, kind) => onTap(at, kind),
      aim: (at, kind) => onAim(at, kind),
      choose: key => onChoose(key),
    })
  }, [camera])

  // The keyboard may reach a target that is out of view.
  const onFocus = useEffectEvent((event: FocusEvent) => {
    const element = event.target as HTMLElement
    const target = targets.find(offered => placeKey(offered) === element.dataset.target)
    if (target && element.matches(':focus-visible')) camera.reveal(placePoint(target))
  })
  // On a place the arrows go to another place. Anywhere else on the board they move the camera.
  const onArrow = useEffectEvent((event: KeyboardEvent) => {
    if (world.current) focusByArrow(event, island, targets, world.current)
  })
  useEffect(() => {
    const element = world.current
    const focus = (event: FocusEvent) => onFocus(event)
    const arrow = (event: KeyboardEvent) => onArrow(event)
    element?.addEventListener('focusin', focus)
    element?.addEventListener('keydown', arrow)
    return () => {
      element?.removeEventListener('focusin', focus)
      element?.removeEventListener('keydown', arrow)
    }
  }, [])

  useImperativeHandle(
    ref,
    () => ({
      locate(place) {
        const { x, y, w } = camera.toScreen(
          place === 'robber' ? robberPoint(robber) : placePoint(place)
        )
        const box = frame.current?.getBoundingClientRect()
        return { x: x + (box?.left ?? 0), y: y + (box?.top ?? 0), w }
      },
      piece: place =>
        world.current?.querySelector<HTMLElement>(
          `[data-piece="${place === 'robber' ? place : placeKey(place)}"]`
        ) ?? null,
      onMove: camera.onMove,
      reveal: place => camera.reveal(placePoint(place)),
      showAll: () => camera.showAll(),
    }),
    [camera, robber, placePoint, robberPoint]
  )

  return (
    <section
      ref={region}
      aria-label={t.board.label}
      className={cn('relative isolate size-full overflow-clip select-none', className)}
    >
      <BoardDescription
        board={board}
        robber={hasRobber ? robber : null}
        buildings={buildings}
        roads={roads}
        players={players}
        longest_road={longestRoad}
        expanded={parts ? view.public : null}
      />
      <div
        ref={frame}
        className="art absolute inset-0 cursor-grab overflow-clip bg-cover bg-center active:cursor-grabbing"
        style={{
          // Dark and soft: twice the pixels would show no more.
          backgroundImage: `url("${sprite('board/table', '1x').url}")`,
        }}
      >
        <div
          ref={world}
          className="pointer-events-none invisible absolute top-0 left-0 size-0 origin-top-left"
        >
          {density && (
            <>
              <div aria-hidden>
                <Sprite name={pageName} x={0} y={0} density={density} />
                {flat?.Shore && <flat.Shore board={board} density={density} />}
                <Tiles board={board} density={density} />
                {flat?.Ground && <flat.Ground view={view.public} density={density} />}
                {hasRobber && <Blocked at={island.hexCentres[robber]} />}
                <HexMarks board={board} targets={targets} />
                <Piers board={board} density={density} />
                <Roads
                  board={board}
                  roads={roads}
                  players={players}
                  density={density}
                  flat={flat}
                  view={view.public}
                />
                {Layer && (
                  <Layer
                    view={view.public}
                    density={density}
                    placing={placingOf(targets, pending)}
                  />
                )}
                <Ships board={board} density={density} />
                <Shields board={board} density={density} />
                <Buildings
                  board={board}
                  buildings={buildings}
                  players={players}
                  density={density}
                  flat={flat}
                  view={view.public}
                  placing={placingOf(targets, pending)}
                  replaced={[...targets, ...(pending ? [pending] : [])]
                    .filter(({ as }) => as === 'city')
                    .map(({ id }) => id)}
                />
                {flat?.Above && (
                  <flat.Above
                    view={view.public}
                    density={density}
                    placing={placingOf(targets, pending)}
                  />
                )}
                {hasRobber && (
                  <Robber
                    at={robberPoint(robber)}
                    density={density}
                    leaving={(selection ?? pending)?.as === 'robber'}
                  />
                )}
              </div>
              <Targets
                board={board}
                targets={targets}
                quiet={quiet}
                selection={selection}
                pending={pending}
                colour={players[view.type === 'seat' ? view.seat : 0].colour}
                density={density}
                expanded={view.public.expansion ? view.public : null}
              />
            </>
          )}
          {children}
        </div>
      </div>
      <ZoomControls camera={camera} insets={insets} />
    </section>
  )
}
