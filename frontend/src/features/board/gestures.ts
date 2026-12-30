import type { Camera } from './camera'
import type { Point } from './geometry'

export type PointerKind = 'mouse' | 'touch'

/** What the gestures need of a camera. The one of the 3D table can also tilt. */
export type GestureCamera = Pick<
  Camera,
  'hold' | 'drag' | 'release' | 'zoomBy' | 'panBy' | 'showAll' | 'getStatus' | 'subscribe'
> & { tiltBy?: (degrees: number) => void }

interface Actions {
  /** A tap or click, not the end of a drag. */
  tap: (at: Point, kind: PointerKind) => boolean
  /** Where the mouse is or a finger presses, or null. */
  aim: (at: Point | null, kind: PointerKind) => void
  /** A target chosen by keyboard or by a screen reader. */
  choose: (key: string) => void
}

/** How far a pointer may slip in a tap, in CSS pixels. */
const SLOP = { mouse: 4, touch: 10 }
const DOUBLE_TAP = { ms: 320, distance: 40, zoom: 2 }
/** The part of a drag that decides the speed at its end, in ms. */
const THROW_WINDOW = 80
const KEY_ZOOM = 1.4
const KEY_PAN = 80
/** Degrees for a key, and for each pixel of a drag. */
const TILT = { key: 6, drag: 0.22 }
/** Two fingers that go up or down together tilt. Once they have parted this much, they pinch. */
const PINCH = 14

/** Whether the page or a panel around the board scrolls up and down. */
function insideScroller(element: HTMLElement): boolean {
  for (let node = element.parentElement; node; node = node.parentElement) {
    if (node.scrollHeight <= node.clientHeight + 1) continue
    if (node === document.scrollingElement) return true
    if (/auto|scroll/.test(getComputedStyle(node).overflowY)) return true
  }
  return false
}

/**
 * Pan, pinch, wheel, double tap and keys for the board. A camera that can tilt does so with the
 * second button of the mouse, with two fingers that move up or down together, and with Page Up and
 * Page Down.
 *
 * On a page that scrolls, the wheel and a vertical swipe belong to the page while the whole
 * island is in view; pinch, double tap, ctrl + wheel and the buttons still zoom. Closer than
 * that, or on a page that does not scroll, the board takes them all.
 */
export function attachGestures(
  region: HTMLElement,
  element: HTMLElement,
  camera: GestureCamera,
  actions: Actions
): () => void {
  const pointers = new Map<number, Point>()
  let kind: PointerKind = 'mouse'
  let start: Point = { x: 0, y: 0 }
  let grip = { x: 0, y: 0, spread: 0 }
  let dragging = false
  let trail: (Point & { time: number })[] = []
  let missed = { x: 0, y: 0, time: -Infinity }
  let pageScrolls = false
  /** What two fingers, or the second button of the mouse, are doing. */
  let pair: { spread: number; x: number; y: number; does: 'tilt' | 'pinch' | null } | null = null
  let tiltFrom: number | null = null

  const position = (event: MouseEvent): Point => {
    const { left, top } = element.getBoundingClientRect()
    return { x: event.clientX - left, y: event.clientY - top }
  }

  /** The middle of the fingers, and how far they are from it. */
  const measure = () => {
    const points = [...pointers.values()]
    const x = points.reduce((sum, point) => sum + point.x, 0) / points.length
    const y = points.reduce((sum, point) => sum + point.y, 0) / points.length
    const spread = Math.hypot(points[0].x - x, points[0].y - y)
    return { x, y, spread }
  }

  const updateTouchAction = () => {
    pageScrolls = insideScroller(region)
    element.style.touchAction = pageScrolls && camera.getStatus().fitted ? 'pan-y' : 'none'
  }

  const onPointerDown = (event: PointerEvent) => {
    if (event.pointerType === 'mouse' && event.button === 2 && camera.tiltBy) {
      tiltFrom = event.clientY
      element.setPointerCapture(event.pointerId)
      return
    }
    if (event.pointerType === 'mouse' && event.button !== 0) return
    kind = event.pointerType === 'mouse' ? 'mouse' : 'touch'
    const at = position(event)
    pointers.set(event.pointerId, at)
    camera.hold()
    if (pointers.size === 1) {
      dragging = false
      start = at
      actions.aim(at, kind)
    } else {
      dragging = true
      actions.aim(null, kind)
    }
    trail = []
    grip = measure()
    pair = pointers.size === 2 ? { ...grip, does: camera.tiltBy ? null : 'pinch' } : null
  }

  /** Whether two fingers tilt, once it is clear what they do. */
  const pairDoes = (next: typeof grip) => {
    if (!pair || pair.does) return pair?.does
    if (Math.abs(next.spread - pair.spread) > PINCH / 2 || Math.abs(next.x - pair.x) > PINCH) {
      pair.does = 'pinch'
    } else if (Math.abs(next.y - pair.y) > PINCH) pair.does = 'tilt'
    return pair.does
  }

  const onPointerMove = (event: PointerEvent) => {
    if (tiltFrom !== null) {
      camera.tiltBy?.((event.clientY - tiltFrom) * TILT.drag)
      tiltFrom = event.clientY
      return
    }
    const at = position(event)
    if (!pointers.has(event.pointerId)) {
      if (event.pointerType === 'mouse') actions.aim(at, 'mouse')
      return
    }
    pointers.set(event.pointerId, at)
    if (!dragging) {
      if (Math.hypot(at.x - start.x, at.y - start.y) < SLOP[kind]) return
      dragging = true
      actions.aim(null, kind)
      // From here, so that the board does not jump by the slop.
      grip = measure()
    }
    // Only now: a captured pointer would send the click of a tap to the board, not to the target.
    if (!element.hasPointerCapture(event.pointerId)) element.setPointerCapture(event.pointerId)
    const next = measure()
    if (pair && pointers.size === 2) {
      const does = pairDoes(next)
      if (does === 'tilt') camera.tiltBy?.((next.y - grip.y) * TILT.drag)
      if (does !== 'pinch') {
        if (does) grip = next
        return
      }
    }
    const factor = pointers.size > 1 && grip.spread > 0 ? next.spread / grip.spread : 1
    camera.drag(next.x - grip.x, next.y - grip.y, factor, next)
    grip = next
    trail.push({ x: next.x, y: next.y, time: event.timeStamp })
    trail = trail.filter(({ time }) => event.timeStamp - time <= THROW_WINDOW)
  }

  const onPointerEnd = (event: PointerEvent) => {
    if (event.pointerType === 'mouse' && event.button === 2) tiltFrom = null
    if (!pointers.delete(event.pointerId)) return
    if (pointers.size > 0) {
      pair = null
      grip = measure()
      trail = []
      return
    }
    if (event.pointerType !== 'mouse') actions.aim(null, kind)
    const first = trail[0]
    const last = trail[trail.length - 1]
    // A finger that waits before it lifts does not throw.
    const time = first ? event.timeStamp - first.time : 0
    if (dragging && time > 0) {
      camera.release((last.x - first.x) / time, (last.y - first.y) / time)
    } else {
      camera.release(0, 0)
    }
  }

  const onPointerLeave = (event: PointerEvent) => {
    if (event.pointerType === 'mouse' && pointers.size === 0) actions.aim(null, 'mouse')
  }

  const onClick = (event: MouseEvent) => {
    if (event.detail === 0) {
      const target = (event.target as Element).closest<HTMLElement>('[data-target]')
      if (target?.dataset.target) actions.choose(target.dataset.target)
      return
    }
    if (dragging) return
    const at = position(event)
    if (actions.tap(at, kind)) return
    const near = Math.hypot(at.x - missed.x, at.y - missed.y) < DOUBLE_TAP.distance
    if (near && event.timeStamp - missed.time < DOUBLE_TAP.ms) {
      missed.time = -Infinity
      if (camera.getStatus().closest) camera.showAll()
      else camera.zoomBy(DOUBLE_TAP.zoom, at)
    } else {
      missed = { ...at, time: event.timeStamp }
    }
  }

  const onWheel = (event: WheelEvent) => {
    const { fitted } = camera.getStatus()
    if (pageScrolls && !event.ctrlKey && fitted) return
    event.preventDefault()
    const lines = event.deltaMode === WheelEvent.DOM_DELTA_PIXEL ? 1 : 24
    // A pinch on a trackpad arrives as ctrl + wheel with small steps.
    const speed = event.ctrlKey && Math.abs(event.deltaY) < 40 ? 0.01 : 0.002
    const delta = Math.max(-240, Math.min(240, event.deltaY * lines))
    camera.zoomBy(Math.exp(-delta * speed), position(event), 'wheel')
  }

  // Two fingers are always a pinch, also where one finger scrolls the page.
  const onTouchStart = (event: TouchEvent) => {
    if (event.touches.length > 1 && event.cancelable) event.preventDefault()
  }

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented) return
    const pan = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[
      event.key
    ]
    if (event.key === '+' || event.key === '=') camera.zoomBy(KEY_ZOOM, undefined, 'jump')
    else if (event.key === '-') camera.zoomBy(1 / KEY_ZOOM, undefined, 'jump')
    else if (event.key === '0') camera.showAll(true)
    else if (event.key === 'PageUp' && camera.tiltBy) camera.tiltBy(TILT.key)
    else if (event.key === 'PageDown' && camera.tiltBy) camera.tiltBy(-TILT.key)
    else if (pan && !camera.getStatus().fitted) camera.panBy(pan[0] * KEY_PAN, pan[1] * KEY_PAN)
    else return
    event.preventDefault()
  }

  const listening = new AbortController()
  const { signal } = listening
  element.addEventListener('pointerdown', onPointerDown, { signal })
  element.addEventListener('pointermove', onPointerMove, { signal })
  element.addEventListener('pointerup', onPointerEnd, { signal })
  element.addEventListener('pointercancel', onPointerEnd, { signal })
  element.addEventListener('pointerleave', onPointerLeave, { signal })
  element.addEventListener('click', onClick, { signal })
  if (camera.tiltBy) {
    element.addEventListener('contextmenu', event => event.preventDefault(), { signal })
  }
  element.addEventListener('wheel', onWheel, { signal, passive: false })
  element.addEventListener('touchstart', onTouchStart, { signal, passive: false })
  region.addEventListener('keydown', onKeyDown, { signal })
  const unsubscribe = camera.subscribe(updateTouchAction)
  const observer = new ResizeObserver(updateTouchAction)
  observer.observe(region)
  observer.observe(document.body)
  updateTouchAction()

  return () => {
    listening.abort()
    unsubscribe()
    observer.disconnect()
  }
}
