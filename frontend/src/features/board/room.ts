import type { Bounds } from './geometry'

/** How the island lies in the free area: a part of its largest size, and how far from the middle in px. */
export interface Room {
  size: number
  dx: number
  dy: number
}

export const WHOLE: Room = { size: 1, dx: 0, dy: 0 }
/** Smaller than this it is not worth it: then the player comes closer with two fingers. */
const LEAST = 0.7
const STEP = 0.02
/** Places to try at each side of the middle. */
const TRIES = 6
/** Air between a harbour and a thing, in px. */
const AIR = 3

const overlap = (a: Bounds, b: Bounds) =>
  a.left < b.right + AIR &&
  a.right > b.left - AIR &&
  a.top < b.bottom + AIR &&
  a.bottom > b.top - AIR
const moved = ({ left, top, right, bottom }: Bounds, dx: number, dy: number): Bounds => ({
  left: left + dx,
  top: top + dy,
  right: right + dx,
  bottom: bottom + dy,
})

/**
 * The largest island of which nothing lies under the plates, the bank or the buttons, as near to the
 * middle as can be. Panels that take a whole side are insets of the camera already, and are not here.
 *
 * @param things What lies on the table, in px of the board.
 * @param free The part of the window between the insets.
 * @param boxesAt The corners, numbers and harbours of the island, in px of the board.
 */
export function findRoom(
  things: readonly Bounds[],
  free: Bounds,
  boxesAt: (room: Room) => Bounds[]
): Room {
  if (things.length === 0) return WHOLE
  for (let size = 1; size >= LEAST; size -= STEP) {
    const boxes = boxesAt({ size, dx: 0, dy: 0 })
    const reach = (edge: keyof Bounds) => {
      const edges = boxes.map(box => box[edge])
      return edge === 'left' || edge === 'top' ? Math.min(...edges) : Math.max(...edges)
    }
    const ways = (low: number, high: number) => {
      const steps = Array.from({ length: TRIES }, (_, index) => (index + 1) / TRIES)
      return [0, ...steps.flatMap(step => [step * Math.min(0, low), step * Math.max(0, high)])]
    }
    const across = ways(free.left - reach('left'), free.right - reach('right'))
    const down = ways(free.top - reach('top'), free.bottom - reach('bottom'))
    const shifts = across
      .flatMap(dx => down.map(dy => ({ dx, dy })))
      .sort((a, b) => Math.hypot(a.dx, a.dy) - Math.hypot(b.dx, b.dy))
    const isClear = (all: Bounds[]) => !all.some(box => things.some(thing => overlap(box, thing)))
    const found = shifts.find(
      ({ dx, dy }) =>
        isClear(boxes.map(box => moved(box, dx, dy))) && isClear(boxesAt({ size, dx, dy }))
    )
    if (found) return { size, ...found }
  }
  return WHOLE
}

/** The buttons of the board, which are part of it and lie over its corners, in px of the board. */
export function toolsOver(board: HTMLElement): Bounds[] {
  const { left, top } = board.getBoundingClientRect()
  const around = board.closest('[data-table]') ?? board
  return [...around.querySelectorAll<HTMLElement>('[data-board-tools]')]
    .flatMap(tool => (tool.matches('button') ? [tool] : [...tool.querySelectorAll('button')]))
    .filter(button => button.checkVisibility())
    .map(button => moved(button.getBoundingClientRect(), -left, -top))
}
