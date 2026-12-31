/**
 * What Caravanas y Fronteras puts on the 3D table, on the developer page: every piece of each scenario
 * is seen where docs/ART3D.md wants it, and covers no number. The browsers draw with the processor, so
 * the windows are small and the level is the low one. People place these pieces in caravanas.spec.ts.
 */
import { t } from '../src/i18n/es'
import { expect, test, type Page } from './fixtures'
import { difference, type Rgb } from './support/colour'
import {
  atRest,
  groundOf,
  isLaid,
  ISLAND,
  keepsBudget,
  measured,
  type Picture,
  type Spot,
} from './support/table3d'

test.use({ boardView: 'low', viewport: { width: 640, height: 560 } })

/** From a corner or a hexagon, in sides of a hexagon: right, up and towards the player. */
interface Seen {
  what: string
  corner?: number
  hex?: number
  at: readonly [x: number, y: number, z: number]
  /** The share of the pixels there that it changes, at least. */
  share?: number
}
const MILL = 0.12
const HOUSE = 0.2

const SCENARIOS: Record<string, Seen[]> = {
  river_mills: [
    { what: 'the lake', hex: 9, at: [0.3, 0, 0.45] },
    { what: 'the river', corner: 45, at: [0, 0, 0.5] },
    { what: 'its spring', corner: 23, at: [0, 0, 0] },
    { what: 'its mouth', corner: 49, at: [0, 0, 0.1] },
    { what: 'a bridge', corner: 28, at: [0.43, 0.1, 0.25] },
    { what: 'a mill on the left', corner: 30, at: [-0.36, MILL, -0.05] },
    {
      what: 'a mill on the right, where the sea is on the left',
      corner: 33,
      at: [0.36, MILL, 0.1],
    },
  ],
  fair: [
    { what: 'the fair', hex: 8, at: [0, 0.1, 0.55] },
    // Pale, so it changes less.
    { what: 'where it goes next', hex: 13, at: [0, 0.1, 0.55], share: 0.3 },
  ],
  lanterns: [{ what: 'the caravan in front of a house', corner: 35, at: [0, 0.2, 0.28] }],
  coast_fires: [
    { what: 'one bundle of cargo', hex: 11, at: [-0.25, 0.15, 0.55] },
    { what: 'the second bundle', hex: 12, at: [0.02, 0.15, 0.62] },
    { what: 'a beacon', hex: 6, at: [0.38, 0.2, 0.52] },
    { what: 'a rider on a road', corner: 35, at: [-0.13, 0.2, 0.5] },
    { what: 'a rider across country', corner: 28, at: [0, 0.2, -0.5] },
  ],
  workshops: [
    ...[13, 17, 19, 34, 36].map(corner => ({
      what: `the workshop on corner ${corner}`,
      corner,
      at: [0, HOUSE, 0] as const,
    })),
    { what: 'the first wagon at a house', corner: 30, at: [0.44, 0.1, 0.1] },
    { what: 'the second one', corner: 30, at: [-0.44, 0.1, 0.1] },
    { what: 'one of two on a road', corner: 36, at: [0.1, 0.17, 0.33] },
    { what: 'the other', corner: 36, at: [-0.1, 0.17, 0.33] },
    // Two rows of stones, with the mark of the player between them.
    { what: 'a paved road', corner: 35, at: [0.25, 0.09, -0.14], share: 0.15 },
  ],
  duel: [
    { what: 'a house of the settlers', corner: 24, at: [0, HOUSE, 0] },
    { what: 'a road of the settlers', corner: 24, at: [0, 0.08, 0.5] },
  ],
}

/** Which share of the pixels in the oval of a box is another one in the second picture. */
function changed(one: Picture, other: Picture, [left, top, right, bottom]: number[]): number {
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

async function table(page: Page, search: string) {
  await page.goto(`/dev/tablero3d?level=low&bare=true&${search}`)
  await isLaid(page)
  return atRest(page)
}

for (const [name, pieces] of Object.entries(SCENARIOS)) {
  test(`${name}: its pieces are on the table, and every number is free`, async ({ page }) => {
    // Two whole tables, and the processor draws them.
    test.setTimeout(150_000)
    await page.emulateMedia({ reducedMotion: 'reduce' })
    const full = await table(page, `position=${name}`)
    const onScreen = await groundOf(page)
    const plain = await table(page, `position=${name}&plain=true`)
    const box = (spot: Spot, [right, up, near]: Seen['at'], reach: number) => {
      const { x, y, wide, deep } = onScreen(spot.x + right, spot.z + near)
      // What the ground loses of its depth is the height.
      const top = y - up * Math.sqrt(Math.max(0, wide ** 2 - deep ** 2))
      const [dx, dy] = [reach * wide, reach * deep]
      return [x - dx, top - dy, x + dx, top + dy]
    }
    for (const { what, corner, hex, at, share = 0.5 } of pieces) {
      const spot = corner === undefined ? ISLAND.hexes[hex!] : ISLAND.corners[corner]
      expect.soft(changed(full, plain, box(spot, at, 0.08)), what).toBeGreaterThan(share)
    }
    for (const [hex, spot] of ISLAND.hexes.entries()) {
      // The lake has no number, and the desert under it neither.
      if (hex === 9) continue
      // Its figure and its dots, without the wooden rim.
      const number = box(spot, [0, 0.06, 0], 0.2)
      expect.soft(changed(full, plain, number), `the number of hexagon ${hex}`).toBeLessThan(0.02)
    }
  })
}

test('six players: the fullest table keeps its budget', async ({ page }) => {
  test.setTimeout(150_000)
  await page.setViewportSize({ width: 240, height: 320 })
  await page.goto('/dev/tablero3d?position=workshops_large&level=low')
  await isLaid(page)
  keepsBudget(await measured(page), 'low')
  await page
    .getByRole('combobox', { name: t.board.dev.position })
    .selectOption({ value: 'river_mills_large' })
  await expect(page).toHaveURL(/river_mills_large/)
  await isLaid(page)
  keepsBudget(await measured(page), 'low')
})

test('only its games download its pieces', async ({ page }) => {
  test.setTimeout(150_000)
  const asked: string[] = []
  page.on('request', request => {
    if (/caravanas[^/]*\.glb|Scene3D/.test(request.url())) asked.push(request.url())
  })
  await page.goto('/dev/tablero3d?position=late&level=low&bare=true')
  await isLaid(page)
  expect(asked).toEqual([])
  await page.goto('/dev/tablero3d?position=fair&level=low&bare=true')
  await isLaid(page)
  // The pieces and their lines come together with the scene, and only those of this level.
  expect(asked.filter(url => url.includes('caravanas.low.glb'))).toHaveLength(1)
  expect(asked.filter(url => url.includes('Scene3D'))).toHaveLength(1)
  expect(asked).toHaveLength(2)
})
