import {
  useEffect,
  useEffectEvent,
  useImperativeHandle,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
} from 'react'
import { Canvas, type RootState } from '@react-three/fiber'
import { PCFShadowMap, PerspectiveCamera, WebGLRenderer } from 'three'
import { BoardDescription } from '@/features/board/BoardDescription'
import type { BoardProps } from '@/features/board/Board'
import { clearWidth, type BoardTarget } from '@/features/board/aim'
import { focusByArrow } from '@/features/board/arrows'
import type { Insets } from '@/features/board/camera'
import { LARGE, layoutOf, placeKey, type Bounds, type Point } from '@/features/board/geometry'
import { attachGestures, type PointerKind } from '@/features/board/gestures'
import { toolsOver } from '@/features/board/room'
import { ZoomControls } from '@/features/board/ZoomControls'
import { hasBaseExtras, partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import { aimOnScreen } from './aim'
import { Buttons } from './Buttons'
import { TableCamera } from './camera'
import { Lifts } from './lift'
import { beginDrawing, LOOKS, type Level } from './level'
import { Models, type OwnLayer } from './models'
import { Show } from './motion/Show'
import { Pace, PaceContext } from './pace'
import { Scene } from './Scene'
import { useIsNight } from './useIsNight'
import { useOpening } from './useOpening'
import { Watch } from './Watch'
import { islandOutline, islandParts, toWorld, worldOf } from './world'

export interface Board3DProps extends BoardProps {
  level: Level
  /** The picture cannot go on. The flat board takes its place. */
  onFail: (why?: 'missing') => void
  /** Whether the table is there to be seen: its picture is on the screen. */
  onLaid?: (isLaid: boolean) => void
  /** Never change the level by itself, however slow it is: for the developer page. */
  isPinned?: boolean
  /** For the developer page: the state of three.js, once the first picture is there. */
  onReady?: (state: RootState) => void
}

const NO_TARGETS: readonly BoardTarget[] = []
const NO_INSETS: Insets = {}
/** A little more than a finger, so that the next tap is easy. */
const CLEAR = 1.1
/** How long a lost graphics context may take to come back, in ms. */
const PATIENCE = 2000

/**
 * The board as a table in 3D: docs/ART3D.md. The same props, handle, names and gestures as the flat
 * `Board`, so nobody around it needs to know which one is on screen. The canvas only shows; what a
 * player can reach is HTML over it.
 */
export default function Board3D({
  view,
  targets = NO_TARGETS,
  quiet = NO_TARGETS,
  selection = null,
  onPick,
  onAim: onAimed,
  pending = null,
  insets = NO_INSETS,
  opensBefore = null,
  children,
  className,
  level,
  onFail,
  onLaid,
  onReady,
  isPinned = false,
  ref,
}: Board3DProps) {
  const { board, robber, buildings, roads, players, longest_road: longestRoad } = view.public
  const region = useRef<HTMLElement>(null)
  const frame = useRef<HTMLDivElement>(null)
  const [camera] = useState(() => new TableCamera())
  const island = layoutOf(board)
  const world = worldOf(board)
  const { placeSpot, robberSpot } = world
  const [eye] = useState(() => {
    const lens = new PerspectiveCamera()
    // Scene.tsx sets it from `camera`.
    return Object.assign(lens, { manual: true })
  })
  const [lifts] = useState(() => new Lifts())
  const [show] = useState(() => new Show(camera))
  const { expansion } = view.public
  const own = (expansion && partsOf(expansion).Layer3D) ?? null
  const models = useModels(level, island === LARGE, own, () => onFail('missing'))
  const [pace] = useState(() => new Pace())
  const hasPicture = useSyncExternalStore(pace.subscribe, pace.hasPicture)
  const hasIsland = models.hasIsland()
  const isLaid = hasIsland && hasPicture
  const tellLaid = useEffectEvent((now: boolean) => onLaid?.(now))
  useEffect(() => {
    if (isLaid) models.tellSeen()
    tellLaid(isLaid)
    return () => tellLaid(false)
  }, [isLaid, models])
  const forgetBegun = useRef<(() => void) | null>(null)
  useEffect(() => () => forgetBegun.current?.(), [])
  const isNight = useIsNight()
  const [aimed, setAimed] = useState('')
  const { top, right, bottom, left, things } = insets
  const [hallOf, setHallOf] = useState<Level | null>(null)
  const opening = useOpening({
    camera,
    pace,
    level,
    before: opensBefore,
    isLaid,
    hasHall: hallOf === level,
  })

  useLayoutEffect(() => {
    const element = frame.current
    if (!element) return
    const outline = islandOutline(board)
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
        outline,
        parts
      )
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    return () => observer.disconnect()
  }, [camera, board, top, right, bottom, left, things])
  // The picture has no elements: this says to the specs where its corners, numbers and harbours are.
  useLayoutEffect(() => {
    const tell = () => {
      if (camera.isMoving || !frame.current) return
      const parts = camera.partsOnScreen().map(box => Object.values(box).map(Math.round))
      frame.current.dataset.parts = JSON.stringify(parts)
    }
    tell()
    return camera.onMove(tell)
  }, [camera])
  useEffect(() => () => camera.stop(), [camera])
  useLayoutEffect(() => {
    show.setFrame(frame.current)
    return () => show.setFrame(null)
  }, [show])
  // Buttons and notes lie on places of the table: the eye must not lean away from them.
  const isBusy = targets.length + quiet.length > 0 || !!selection || !!children
  useEffect(() => show.setBusy(isBusy), [show, isBusy])

  useEffect(() => {
    const all = [...targets, ...quiet]
    camera.allow(Math.max(0, ...all.map(target => clearWidth(island, all, target))) * CLEAR)
  }, [camera, island, targets, quiet])

  // The choice is made or given up: back to where the player was looking.
  useEffect(() => {
    if (!selection) camera.comeBack()
  }, [camera, selection])

  // A press ends the opening shot. On the board it is only that: from the chair nobody can aim.
  const hasEndedShot = useRef(false)
  useEffect(() => {
    const press = () => {
      hasEndedShot.current = camera.isOpening
      camera.stand()
    }
    const listening = { capture: true, passive: true }
    window.addEventListener('pointerdown', press, listening)
    return () => window.removeEventListener('pointerdown', press, listening)
  }, [camera])

  const onTap = useEffectEvent((at: Point, kind: PointerKind) => {
    if (hasEndedShot.current) return true
    const all = [...targets, ...quiet]
    const target = aimOnScreen(world, all, at, camera)
    if (!target) return false
    onPick?.(target)
    // Neighbours within a finger: the table comes closer, so a second tap can correct the first.
    const clear = clearWidth(island, all, target)
    const spot = placeSpot(target)
    if (kind === 'touch' && camera.toScreen(spot).w < clear) camera.approach(spot, clear * CLEAR)
    return true
  })
  const onChoose = useEffectEvent((key: string) => {
    const target = targets.find(offered => placeKey(offered) === key)
    if (target) onPick?.(target)
  })
  const lastAimed = useRef('')
  const onAim = useEffectEvent((at: Point | null, kind: PointerKind) => {
    const target = at && aimOnScreen(world, [...targets, ...quiet], at, camera)
    const key = target ? placeKey(target) : ''
    if (frame.current) frame.current.style.cursor = target ? 'pointer' : ''
    if (key === lastAimed.current) return
    lastAimed.current = key
    setAimed(key)
    if (kind === 'mouse') onAimed?.(target)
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
    if (target && element.matches(':focus-visible')) camera.reveal(placeSpot(target))
  })
  // On a place the arrows go to another place. Anywhere else on the board they move the camera.
  const onArrow = useEffectEvent((event: KeyboardEvent) => {
    if (frame.current) focusByArrow(event, island, targets, frame.current)
  })
  useEffect(() => {
    const element = frame.current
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
          place === 'robber' ? robberSpot(robber) : placeSpot(place)
        )
        const box = frame.current?.getBoundingClientRect()
        return { x: x + (box?.left ?? 0), y: y + (box?.top ?? 0), w }
      },
      // The pieces are not elements here: `show` moves them.
      piece: () => null,
      onMove: camera.onMove,
      reveal: place => camera.reveal(placeSpot(place)),
      showAll: () => camera.showAll(),
      show,
    }),
    [camera, show, robber, placeSpot, robberSpot]
  )

  const look = LOOKS[level]
  return (
    <section
      ref={region}
      aria-label={t.board.label}
      data-view={level}
      data-opening={opening ?? undefined}
      className={cn('relative isolate size-full overflow-clip select-none', className)}
    >
      <BoardDescription
        board={board}
        robber={hasBaseExtras(view.public) ? robber : null}
        buildings={buildings}
        roads={roads}
        players={players}
        longest_road={longestRoad}
        expanded={view.public.expansion ? view.public : null}
      />
      <div
        ref={frame}
        className="absolute inset-0 cursor-grab overflow-clip active:cursor-grabbing"
      >
        <div
          aria-hidden
          className={cn('pointer-events-none absolute inset-0', !isLaid && 'invisible')}
        >
          {hasIsland && (
            <Canvas
              key={level}
              frameloop="demand"
              dpr={[1, look.pixels]}
              camera={eye}
              shadows={look.shadows > 0 ? { type: PCFShadowMap } : false}
              gl={props => {
                forgetBegun.current?.()
                forgetBegun.current = beginDrawing()
                const renderer = new WebGLRenderer({
                  ...props,
                  antialias: look.antialias,
                  stencil: true, // For the outline of the pieces: outline.ts.
                  powerPreference: 'high-performance',
                })
                renderer.shadowMap.autoUpdate = false
                return renderer
              }}
            >
              <PaceContext value={pace}>
                <Scene
                  view={view.public}
                  targets={targets}
                  quiet={quiet}
                  selection={selection}
                  pending={pending}
                  aimed={aimed}
                  colour={players[view.type === 'seat' ? view.seat : 0].colour}
                  camera={camera}
                  models={models}
                  lifts={lifts}
                  show={show}
                  level={level}
                  isNight={isNight}
                  onHall={() => setHallOf(level)}
                />
                <Watch
                  camera={camera}
                  models={models}
                  level={level}
                  patience={PATIENCE}
                  isPinned={isPinned}
                  onFail={onFail}
                  onReady={onReady}
                />
              </PaceContext>
            </Canvas>
          )}
        </div>
        {!isLaid && (
          <p
            role="status"
            className="pointer-events-none absolute inset-0 grid place-content-center text-muted-foreground"
          >
            {t.board.view.loading}
          </p>
        )}
        <Buttons
          board={board}
          targets={targets}
          selection={selection}
          camera={camera}
          expanded={expansion ? view.public : null}
        />
        {children && <OnTable camera={camera}>{children}</OnTable>}
      </div>
      <ZoomControls camera={camera} insets={insets} />
    </section>
  )
}

/** The models of this level. They stay while the table is on screen. */
function useModels(
  level: Level,
  isLarge: boolean,
  own: OwnLayer | null,
  onMissing: () => void
): Models {
  const models = useMemo(() => new Models(level, isLarge, own), [level, isLarge, own])
  const miss = useEffectEvent(onMissing)
  useEffect(() => {
    let isGone = false
    models.load().catch((error: unknown) => {
      console.warn('board3d: a part of the island did not come', error)
      if (!isGone) miss()
    })
    return () => {
      isGone = true
      models.dispose()
    }
  }, [models])
  useSyncExternalStore(models.subscribe, models.getVersion, models.getVersion)
  return models
}

/** Lays what is made for the flat board (`boardStyle`) on the table, in perspective. */
function OnTable({ camera, children }: { camera: TableCamera; children: React.ReactNode }) {
  const layer = useRef<HTMLDivElement>(null)
  useLayoutEffect(() => {
    const follow = () => {
      if (layer.current) layer.current.style.transform = camera.flatTransform(toWorld)
    }
    follow()
    return camera.onMove(follow)
  }, [camera])
  return (
    <div ref={layer} className="pointer-events-none absolute top-0 left-0 size-0 origin-top-left">
      {children}
    </div>
  )
}
