/**
 * What Murallas y Estandartes puts on the 3D table: every kind of piece is seen where
 * assets/src3d/murallas/README.md wants it, and covers no number. The browsers draw with the processor,
 * so the windows are small and the level is the low one.
 */
import { later, t } from '../src/i18n/es'
import { expect, gamePage, test, type Page } from './fixtures'
import {
  atRest,
  changed,
  costOf,
  groundOf,
  isLaid,
  ISLAND,
  keepsBudget,
  measured,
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
const ROOF = 0.1
/** The mountains behind which one city lies: its quarters stand on the ridge. */
const RIDGE = 0.32

const PIECES: Seen[] = [
  // One banner of each player on the same hexagon.
  { what: 'the banner of the first player', hex: 0, at: [-0.47, 0.35, -0.32] },
  { what: 'that of the second', hex: 0, at: [0.42, 0.35, -0.32] },
  { what: 'that of the third', hex: 0, at: [-0.47, 0.35, 0.32] },
  { what: 'that of the fourth', hex: 0, at: [0.42, 0.35, 0.32] },
  { what: 'a company of rank 2', hex: 6, at: [-0.47, 0.35, 0.32] },
  { what: 'a host of rank 3', hex: 9, at: [0.47, 0.35, 0.32] },
  { what: 'a kiln before a city', corner: 8, at: [-0.218, RIDGE - 0.07, 0.3625] },
  { what: 'its stall', corner: 8, at: [0, RIDGE, 0.41] },
  { what: 'its tower', corner: 8, at: [0.218, RIDGE, 0.3625] },
  { what: 'a kiln beside a road', corner: 34, at: [-0.205, ROOF, 0.65] },
  { what: 'a stall beside it', corner: 34, at: [-0.205, ROOF, 0.37] },
  { what: 'a tower on the other side', corner: 34, at: [0.205, ROOF, 0.37] },
  // In front of it stands the wheat.
  { what: 'a wall', corner: 9, at: [-0.28, 0.12, 0.05], share: 0.4 },
  { what: 'a ruin', corner: 2, at: [0.1, 0.45, -0.05] },
  { what: 'the landmark of a fair', corner: 8, at: [0, 0.65, 0.055] },
  { what: 'the citadel', corner: 19, at: [0, 0.65, 0.055] },
  { what: 'the clock in a ruin', corner: 17, at: [0, 0.35, 0.055] },
  { what: 'the pennant at the named city', corner: 8, at: [0.05, 0.4, -1.05] },
]

async function table(page: Page, search: string) {
  await page.goto(`/dev/tablero3d?level=low&bare=true&${search}`)
  await isLaid(page)
  return atRest(page)
}

test('its pieces are on the table, and every number is free', async ({ page }) => {
  // Two whole tables, and the processor draws them.
  test.setTimeout(150_000)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  const full = await table(page, 'position=walls')
  const onScreen = await groundOf(page)
  const plain = await table(page, 'position=walls&plain=true')
  const box = (spot: Spot, [right, up, near]: Seen['at'], reach: number) => {
    const { x, y, wide, deep } = onScreen(spot.x + right, spot.z + near)
    // What the ground loses of its depth is the height.
    const top = y - up * Math.sqrt(Math.max(0, wide ** 2 - deep ** 2))
    const [dx, dy] = [reach * wide, reach * deep]
    return [x - dx, top - dy, x + dx, top + dy]
  }
  for (const { what, corner, hex, at, share = 0.5 } of PIECES) {
    const spot = corner === undefined ? ISLAND.hexes[hex!] : ISLAND.corners[corner]
    expect.soft(changed(full, plain, box(spot, at, 0.07)), what).toBeGreaterThan(share)
  }
  for (const [hex, spot] of ISLAND.hexes.entries()) {
    // Its figure and its dots, without the wooden rim.
    const number = box(spot, [0, 0.06, 0], 0.2)
    expect.soft(changed(full, plain, number), `the number of hexagon ${hex}`).toBeLessThan(0.02)
  }
})

for (const position of ['walls_full', 'walls_full_large'] as const) {
  test(`${position}: the fullest table keeps its budget`, async ({ page }) => {
    test.setTimeout(90_000)
    await page.setViewportSize({ width: 240, height: 320 })
    await page.goto(`/dev/tablero3d?position=${position}&level=low`)
    await isLaid(page)
    keepsBudget(await measured(page), 'low')
  })
}

test.describe('with shadows', () => {
  test.use({ boardView: 'medium' })

  test('the fullest table of four keeps its budget', async ({ page }) => {
    test.setTimeout(150_000)
    await page.setViewportSize({ width: 240, height: 320 })
    await page.goto('/dev/tablero3d?position=walls_full&level=medium')
    await isLaid(page)
    keepsBudget(await measured(page), 'medium')
  })

  // docs/ART3D.md, "Five and six players": a frame that draws the shadows again is over the budget,
  // without the expansion too. Here it may not grow, and the other frames keep the budget.
  test('the fullest table of six keeps its budget while nothing changes', async ({ page }) => {
    test.setTimeout(150_000)
    await page.setViewportSize({ width: 240, height: 320 })
    await page.goto('/dev/tablero3d?position=walls_full_large&level=medium')
    await isLaid(page)
    const cost = await costOf(page)
    keepsBudget(cost, 'medium')
    // As measured in this window on 31 December 2026.
    expect(cost.withShadows.triangles).toBeGreaterThan(cost.triangles)
    expect(cost.withShadows.triangles).toBeLessThanOrEqual(345_562)
    expect(cost.withShadows.calls).toBeLessThanOrEqual(113)
  })
})

test('a banner marches in two steps, and an attack leaves a ruin', async ({ page }) => {
  test.setTimeout(150_000)
  const words = await later.murallas()
  await page.setViewportSize({ width: 400, height: 640 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/dev/murallas?momento=turno')
  const board = page.getByRole('region', { name: t.board.label })
  await expect(page.locator('[data-view=low]')).toBeVisible({ timeout: 90_000 })
  const { places } = gamePage(page)
  const { march } = words.piece
  const button = (name: string | RegExp) =>
    page.getByRole('button', { name, exact: typeof name === 'string' })
  await button(t.game.screen.actions.build).click()
  await button(t.hand.buy.offerNamed(march.confirm, march.name)).click()
  await expect(places).toHaveCount(1)
  await places.press('Enter')
  await expect(page.getByText(march.askTo)).toBeVisible()
  await places.first().press('Enter')
  await button(new RegExp(`^${march.confirm}`)).click()
  expect(await page.getByTestId('sent').textContent()).toContain('"march"')

  // The page tells one event after the other: the eleventh is the attack that a city does not hold.
  await page.goto('/dev/murallas?momento=turno')
  await expect(page.locator('[data-view=low]')).toBeVisible({ timeout: 90_000 })
  const ruins = () => board.getByRole('listitem').filter({ hasText: /ruinas/ })
  await expect(ruins()).toHaveCount(0)
  for (let step = 0; step < 11; step++) await button(t.dev.walls.next).click()
  await expect(ruins()).toHaveCount(1)
  await expect(board).toHaveAttribute('data-view', 'low')
})

test('without motion an attack leaves nothing of the state before it', async ({ page }) => {
  test.setTimeout(150_000)
  await page.setViewportSize({ width: 400, height: 640 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/dev/murallas?momento=turno')
  const board = page.getByRole('region', { name: t.board.label })
  const isThere = async () => {
    await expect(page.locator('[data-view=low]')).toBeVisible({ timeout: 90_000 })
    await expect(page.locator('[data-sprite^="tiles/"]')).toHaveCount(0, { timeout: 90_000 })
    await expect(page.getByText(t.board.view.loading)).toHaveCount(0, { timeout: 90_000 })
  }
  await isThere()
  const button = (name: string) => page.getByRole('button', { name, exact: true })
  // The last of them is an attack that ruins a city and sends a banner home.
  for (let step = 0; step < 11; step++) await button(t.dev.walls.next).click()
  await expect(board.getByRole('listitem').filter({ hasText: /ruinas/ })).toHaveCount(1)
  // The line about it goes by itself, and the island then has more room.
  await expect(page.getByText(/^Cayó la ciudad/)).toHaveCount(0, { timeout: 20_000 })
  // Off the button, which is lit under it.
  await page.mouse.move(0, 0)
  // A slow machine draws two equal pictures before the island takes its new place.
  const settled = async () => {
    let picture = await atRest(page)
    await expect(async () => {
      const before = picture
      picture = await atRest(page)
      expect(changed(before, picture, [0, 0, 399, 639])).toBeLessThan(0.0005)
    }).toPass({ timeout: 30_000, intervals: [2_000] })
    return picture
  }
  const after = await settled()
  // A table that is laid anew knows only the newest state.
  for (const view of ['flat', 'low'] as const) {
    // With the keyboard: a note about the made-up state lies over it.
    await button(t.board.view.open).press('Enter')
    await page.getByRole('radio', { name: t.board.view.options[view] }).check()
    await button(t.common.close).click()
    if (view === 'flat') await expect(page.locator('[data-view=low]')).toHaveCount(0)
  }
  await isThere()
  const anew = await settled()
  const { x, y, width, height } = (await page.locator('[data-free]').boundingBox())!
  // Under that note.
  expect(changed(after, anew, [x, y + 60, x + width, y + height])).toBeLessThan(0.0005)
})

test('only its games download its pieces', async ({ page }) => {
  test.setTimeout(150_000)
  const asked: string[] = []
  page.on('request', request => {
    if (/murallas[^/]*\.glb|Scene3D/.test(request.url())) asked.push(request.url())
  })
  for (const position of ['late', 'fair']) {
    await page.goto(`/dev/tablero3d?position=${position}&level=low&bare=true`)
    await isLaid(page)
    expect(asked.filter(url => url.includes('murallas'))).toEqual([])
  }
  asked.length = 0
  await page.goto('/dev/tablero3d?position=walls&level=low&bare=true')
  await isLaid(page)
  expect(asked.filter(url => url.includes('murallas.low.glb'))).toHaveLength(1)
  expect(asked.filter(url => url.includes('Scene3D'))).toHaveLength(1)
  expect(asked).toHaveLength(2)
})
