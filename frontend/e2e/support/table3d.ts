/** The picture and the cost of the 3D table, for the specs that look at it. */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../../src/i18n/es'
import { expect, type Page } from '../fixtures'
import { difference, type Rgb } from './colour'

/** The colour of each CSS pixel of the window. */
export type Picture = (x: number, y: number) => Rgb

/** The pixels of a picture, four numbers for each, row by row. As text: as numbers they take seconds. */
export async function decoded(page: Page, picture: Buffer) {
  const pixels = await page.evaluate(async text => {
    const bytes = Uint8Array.from(atob(text), letter => letter.charCodeAt(0))
    const image = await createImageBitmap(new Blob([bytes]))
    const brush = new OffscreenCanvas(image.width, image.height).getContext('2d')!
    brush.drawImage(image, 0, 0)
    const { data } = brush.getImageData(0, 0, image.width, image.height)
    let letters = ''
    for (const value of data) letters += String.fromCharCode(value)
    return btoa(letters)
  }, picture.toString('base64'))
  return Buffer.from(pixels, 'base64')
}

export const isLaid = (page: Page) =>
  expect(page.locator('[data-ready=true]')).toBeVisible({ timeout: 90_000 })

/** The whole window, one colour for each CSS pixel, once two pictures in a row are equal. */
export async function atRest(page: Page): Promise<Picture> {
  let picture = Buffer.alloc(0)
  await expect(async () => {
    const before = picture
    picture = await page.screenshot({ scale: 'css' })
    expect(picture.equals(before)).toBe(true)
  }).toPass({ timeout: 30_000, intervals: [400] })
  const data = await decoded(page, picture)
  const { width } = page.viewportSize()!
  return (x: number, y: number): Rgb => {
    const at = (y * width + x) * 4
    return [data[at], data[at + 1], data[at + 2]]
  }
}

/** Which share of the pixels in the oval of a box is another one in the second picture. */
export function changed(
  one: Picture,
  other: Picture,
  [left, top, right, bottom]: number[]
): number {
  let [count, all] = [0, 0]
  for (let y = Math.round(top); y <= bottom; y++) {
    for (let x = Math.round(left); x <= right; x++) {
      const [dx, dy] = [
        (2 * x - left - right) / (right - left),
        (2 * y - top - bottom) / (bottom - top),
      ]
      if (Math.hypot(dx, dy) > 1) continue
      const [a, b]: Rgb[] = [one(x, y), other(x, y)]
      all++
      if (difference(a, b) > 5) count++
    }
  }
  return count / all
}

/** docs/ART3D.md, "How it is built": of one frame, with its shadow pass. */
const BUDGETS = {
  low: { triangles: 80_000, calls: 60 },
  // Of high. It has the same models and one shadow map too, but the processor takes minutes for it.
  medium: { triangles: 250_000, calls: 150 },
}
/** Draws the table a few times, waits for each, and gives its cost. Then the picture is the newest. */
export async function measured(page: Page) {
  await page.getByRole('button', { name: t.board.dev.measure }).press('Enter')
  const cost = page.getByRole('status', { name: t.board.dev.measured })
  await expect(cost).toContainText('withShadows', { timeout: 45_000 })
  return JSON.parse(await cost.innerText()).withShadows as { triangles: number; calls: number }
}
export function keepsBudget(
  cost: { triangles: number; calls: number },
  level: keyof typeof BUDGETS
) {
  expect(cost.triangles).toBeLessThanOrEqual(BUDGETS[level].triangles)
  expect(cost.calls).toBeLessThanOrEqual(BUDGETS[level].calls)
  // The models are all there, not only the frame around them.
  expect(cost.triangles).toBeGreaterThan(30_000)
}

/** A place on the ground, in sides of a hexagon from the middle of the island. */
export interface Spot {
  x: number
  z: number
}
type Drawn = Record<'corners' | 'hexes', { x: number; y: number }[]>
const drawn = JSON.parse(
  readFileSync(fileURLToPath(new URL('../../../contracts/board.json', import.meta.url)), 'utf8')
) as Drawn
const spotOf = ({ x, y }: { x: number; y: number }): Spot => ({
  x: ((x - 5) * Math.sqrt(3)) / 2,
  z: (y - 8) / 2,
})
/** The small island. */
export const ISLAND = { corners: drawn.corners.map(spotOf), hexes: drawn.hexes.map(spotOf) }

/** Solves the equations by Gauss: each row ends with its result. */
function solved(rows: number[][]): number[] {
  rows.forEach((_, i) => {
    const best = rows.slice(i).reduce((a, b) => (Math.abs(a[i]) >= Math.abs(b[i]) ? a : b))
    const at = rows.indexOf(best)
    ;[rows[i], rows[at]] = [rows[at], rows[i]]
    const lead = rows[i][i]
    rows[i] = rows[i].map(value => value / lead)
    rows.forEach((row, other) => {
      if (other !== i) rows[other] = row.map((value, k) => value - row[i] * rows[i][k])
    })
  })
  return rows.map(row => row.at(-1)!)
}

/**
 * Where a place on the ground is in the window, and how many pixels a side of a hexagon has there, to
 * the right and away from the player. The page says where the corners are; four of them give the rest:
 * two on the far coast and two on the near one.
 */
export async function groundOf(page: Page, corners = ISLAND.corners, four = [0, 2, 51, 53]) {
  const boxes = await page.locator('[data-parts]').evaluate(frame => {
    const { x, y } = frame.getBoundingClientRect()
    const parts = JSON.parse((frame as HTMLElement).dataset.parts!) as number[][]
    return parts.map(([left, top, right, bottom]) => [
      (left + right) / 2 + x,
      (top + bottom) / 2 + y,
    ])
  })
  const [a, b, c, d, e, f, g, h] = solved(
    four.flatMap(corner => {
      const { x, z } = corners[corner]
      const [u, v] = boxes[corner]
      return [
        [x, z, 1, 0, 0, 0, -u * x, -u * z, u],
        [0, 0, 0, x, z, 1, -v * x, -v * z, v],
      ]
    })
  )
  const at = (x: number, z: number) => {
    const w = g * x + h * z + 1
    return { x: (a * x + b * z + c) / w, y: (d * x + e * z + f) / w }
  }
  return (x: number, z: number) => ({
    ...at(x, z),
    wide: (at(x + 0.1, z).x - at(x - 0.1, z).x) / 0.2,
    deep: (at(x, z + 0.1).y - at(x, z - 0.1).y) / 0.2,
  })
}

/** The box in the window around a place: right, up and towards the player from a spot on the ground. */
export function boxAt(
  onScreen: Awaited<ReturnType<typeof groundOf>>,
  spot: Spot,
  [right, up, near]: readonly [x: number, y: number, z: number],
  reach: number
) {
  const { x, y, wide, deep } = onScreen(spot.x + right, spot.z + near)
  // What the ground loses of its depth is the height.
  const top = y - up * Math.sqrt(Math.max(0, wide ** 2 - deep ** 2))
  const [dx, dy] = [reach * wide, reach * deep]
  return [x - dx, top - dy, x + dx, top + dy]
}

/** Which share of the pixels in the oval of a box is another one in the second picture. */
export function changed(
  one: Picture,
  other: Picture,
  [left, top, right, bottom]: number[]
): number {
  let [count, all] = [0, 0]
  for (let y = Math.round(top); y <= bottom; y++) {
    for (let x = Math.round(left); x <= right; x++) {
      const [dx, dy] = [
        (2 * x - left - right) / (right - left),
        (2 * y - top - bottom) / (bottom - top),
      ]
      if (Math.hypot(dx, dy) > 1) continue
      const [a, b]: Rgb[] = [one(x, y), other(x, y)]
      all++
      if (difference(a, b) > 5) count++
    }
  }
  return count / all
}
