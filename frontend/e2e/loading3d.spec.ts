/**
 * How the 3D table comes, over a line that is slow or breaks off (support/bad-line.ts): nobody sees it
 * before it is whole, nobody waits for it in their turn, and nothing of it stays behind.
 */
import { t } from '../src/i18n/es'
import { expect, gamePage, test as base, type Page } from './fixtures'
import { openBadLine, type BadLine } from './support/bad-line'

const test = base.extend<{ line: BadLine }>({
  line: async ({ boardView: _view }, use) => {
    const line = await openBadLine()
    await use(line)
    await line.close()
  },
  proxy: async ({ line }, use) => {
    await use({ server: line.address })
  },
})
test.use({ boardView: 'low', viewport: { width: 400, height: 560 } })

const board = (page: Page) => page.getByRole('region', { name: t.board.label })
const preparing = (page: Page) => page.getByText(t.board.view.loading)
const canvas = (page: Page) => page.locator('canvas')
const models = (line: BadLine, name = '') =>
  line.asked.filter(path => path.endsWith('.glb') && path.includes(name))

test('whoever has to act plays on the flat board, and the table comes after their move', async ({
  page,
  line,
}) => {
  test.setTimeout(75_000)
  line.hold(/\.glb$/)
  await page.goto('/dev/construir?moment=main')
  await expect(preparing(page)).toBeVisible({ timeout: 20_000 })
  await expect(canvas(page)).toHaveCount(0)

  // A few seconds later the flat board is there, and it is the only one that can be reached.
  await expect(board(page).locator('[data-sprite^="tiles/"]')).toHaveCount(19, { timeout: 20_000 })
  await expect(board(page)).not.toHaveAttribute('data-view')
  await expect(preparing(page)).toBeHidden()
  await page.getByRole('button', { name: t.game.piece.road, exact: true }).click()
  const { places, placePiece } = gamePage(page)
  await places.first().press('Enter')
  await expect(places.first()).toHaveAttribute('aria-pressed', 'true')

  // The table gets ready behind it, and does not come in the middle of a choice.
  line.release()
  const behind = page.locator('[data-view=low]')
  await expect(behind.locator('canvas')).toBeAttached({ timeout: 25_000 })
  await expect(behind.getByText(t.board.view.loading)).toHaveCount(0, { timeout: 25_000 })
  const stayed = await page.evaluate(async () => {
    const start = performance.now()
    while (performance.now() - start < 2500) {
      if (!document.querySelector('[data-sprite^="tiles/"]')) return false
      await new Promise(resolve => requestAnimationFrame(resolve))
    }
    return true
  })
  expect(stayed).toBe(true)
  await expect(places.first()).toHaveAttribute('aria-pressed', 'true')

  await placePiece.press('Enter')
  await expect(board(page)).toHaveAttribute('data-view', 'low', { timeout: 15_000 })
  await expect(canvas(page)).toBeVisible()
  await expect(page.locator('[data-sprite^="tiles/"]')).toHaveCount(0)
})

test('a file that breaks off is asked for again, and until then nobody sees the table', async ({
  page,
  line,
}) => {
  test.setTimeout(60_000)
  line.breakOff(/terrain_b/, 2)
  line.breakOff(/\/(sea|hall)\./)
  await page.goto('/dev/tablero3d?position=late&level=low&bare=true')
  await expect.poll(() => models(line, 'terrain_b').length, { timeout: 20_000 }).toBe(2)
  await expect(preparing(page)).toBeVisible()
  await expect(canvas(page)).toHaveCount(0)

  // Without its sea and its hall the table is there all the same.
  await expect(canvas(page)).toBeVisible({ timeout: 25_000 })
  await expect(preparing(page)).toHaveCount(0)
  expect(models(line, 'terrain_b')).toHaveLength(3)
  // What a player needs came first, and nothing that the game does not show.
  await expect.poll(() => models(line, 'sea').length).toBeGreaterThan(1)
  const order = models(line).map(path => path.replace(/^.*\/|\.low\.glb$/g, ''))
  const first = order.indexOf('sea')
  expect(new Set(order.slice(0, first))).toEqual(
    new Set(['dice', 'pieces', 'terrain_a', 'terrain_b'])
  )
  expect(order.slice(first).filter(name => !['sea', 'hall'].includes(name))).toEqual([])
  // Nor the pieces of any expansion: this game has none.
  expect(line.asked.filter(path => path.includes('Scene3D'))).toEqual([])
})

test('without a part of the island the game goes on, flat', async ({ page, line }) => {
  test.setTimeout(60_000)
  line.breakOff(/pieces/)
  await page.goto('/dev/mesa3d?momento=turno')
  await expect(page.getByText(t.board.view.missingHint)).toBeVisible({ timeout: 40_000 })
  await expect(board(page).locator('[data-sprite^="tiles/"]')).toHaveCount(19)
  await expect(canvas(page)).toHaveCount(0)
  expect(models(line, 'pieces')).toHaveLength(4)
})

test('a table that goes away leaves nothing behind', async ({ page }) => {
  test.setTimeout(90_000)
  await page.setViewportSize({ width: 320, height: 320 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/dev/tablero3d?position=beginner&level=low')
  // The page keeps only weak notes of each canvas: they do not hold it.
  await page.evaluate(() => Object.assign(window, { seen: [] }))
  const next = page.getByRole('combobox', { name: t.board.dev.position })
  // One of them with the scene of an expansion, and with pieces that get a pale edge of their own.
  for (const position of ['late', 'river_mills', 'empty', 'beginner']) {
    await expect(canvas(page)).toBeVisible({ timeout: 40_000 })
    await canvas(page).evaluate(canvas => {
      ;(window as unknown as { seen: WeakRef<Element>[] }).seen.push(new WeakRef(canvas))
    })
    // Another position is another table, with a canvas and a renderer of its own.
    await next.selectOption(position)
  }
  await expect(canvas(page)).toBeVisible({ timeout: 40_000 })
  // React may still hold the last one that went away.
  const alive = async () => {
    await page.requestGC()
    return page.evaluate(
      () =>
        (window as unknown as { seen: WeakRef<Element>[] }).seen.filter(canvas => canvas.deref())
          .length
    )
  }
  await expect.poll(alive, { timeout: 15_000 }).toBeLessThanOrEqual(1)
})
