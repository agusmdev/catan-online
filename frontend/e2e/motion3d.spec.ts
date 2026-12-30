/**
 * What moves on the 3D table, on its page for developers and in the low level, because these browsers
 * draw with the processor. How it looks is for eyes; here is what it must never do. The scenes of the
 * flat board, with real games, are in motion.spec.ts.
 */
import { t } from '../src/i18n/es'
import { expect, test, type Page } from './fixtures'
import { throwInLesson } from './support/film'

// And patient: on the flat board, where a page that draws this slowly ends, other things move.
test.use({ boardView: 'low' })

const text = t.dev.motion3d
const motion = (page: Page) => page.getByTestId('motion')
const play = (page: Page, scene: keyof typeof text.scenes) =>
  page.getByRole('button', { name: text.scenes[scene], exact: true }).click()

/** From now on the page writes down each paper that crosses the table, with its data. */
async function film(page: Page) {
  await motion(page).evaluate(layer => {
    const film: Record<string, string | undefined>[] = []
    Object.assign(window, { film })
    new MutationObserver(records => {
      for (const node of records.flatMap(({ addedNodes }) => [...addedNodes])) {
        if (node instanceof HTMLElement && node.dataset.motion) film.push({ ...node.dataset })
      }
    }).observe(layer, { childList: true })
  })
}
const filmed = (page: Page) =>
  page.evaluate(() => (window as unknown as { film: Record<string, string>[] }).film)

async function open(page: Page) {
  await page.setViewportSize({ width: 900, height: 640 })
  await page.goto('/dev/movimiento3d?level=low')
  const board = page.getByRole('region', { name: t.board.label })
  await expect(board).toHaveAttribute('data-view', 'low', { timeout: 25_000 })
  await expect(page.locator('canvas')).toBeVisible({ timeout: 25_000 })
  await film(page)
}

test.afterEach(async ({ page }) => {
  // All of it happened on the 3D table: a page may leave it by itself.
  await expect(page.getByRole('region', { name: t.board.label })).toHaveAttribute(
    'data-view',
    'low'
  )
})

test('each move shows its papers, hides what is secret, and leaves nothing', async ({ page }) => {
  test.setTimeout(60_000)
  await open(page)

  await play(page, 'ladron')
  await expect.poll(async () => (await filmed(page)).length).toBe(1)
  expect((await filmed(page))[0]).toMatchObject({ motion: 'card', cardShown: 'back' })

  await play(page, 'miLadron')
  await expect.poll(async () => (await filmed(page)).length).toBe(2)
  expect((await filmed(page))[1]).toMatchObject({ motion: 'card', cardShown: 'ore' })

  await play(page, 'banco')
  await expect.poll(async () => (await filmed(page)).length).toBe(6)
  expect((await filmed(page)).at(-1)).toMatchObject({ from: 'bank-brick', to: 'seat-0' })

  // Several moves in a row: the last one wins, and then the layer is empty.
  await page.getByRole('button', { name: text.fast }).click()
  await expect(motion(page).locator('[data-paper]')).toHaveCount(0, { timeout: 15_000 })
})

/**
 * Plays a harvest in the page. `plates` is when the plates of the players changed, in ms, and `rate`
 * how fast the dice of the screen came back at the end: 1 is their own pace.
 */
const harvest = (page: Page, how: 'watch' | 'tap' | 'next') =>
  page.evaluate(
    how =>
      new Promise<{ plates: number; rate: number }>(done => {
        const { play } = window as unknown as { play: (name: string) => void }
        const plates = () =>
          [...document.querySelectorAll('[data-plate]')].map(plate => plate.textContent).join()
        const before = plates()
        const start = performance.now()
        let hidden: Animation | undefined
        play('cosecha')
        const look = () => {
          if (!hidden) {
            // The dice of the screen wait for the thrown ones. From here on somebody may be in a hurry.
            hidden = document.querySelector('[data-table=dice]')?.getAnimations()[0]
            if (hidden && how === 'tap') document.body.click()
            if (hidden && how === 'next') play('banco')
          }
          const ms = performance.now() - start
          const isOver = plates() !== before && hidden?.playState !== 'running'
          if (plates() !== before) changed ??= ms
          if (isOver || ms > 10_000)
            done({ plates: changed ?? ms, rate: hidden?.playbackRate ?? 0 })
          else requestAnimationFrame(look)
        }
        let changed: number | undefined
        look()
      }),
    how
  )

test('no panel says the result before the dice, and a tap or the next move ends the wait', async ({
  page,
}) => {
  test.setTimeout(60_000)
  await open(page)
  // The dice rest after 850 ms. A slow machine shows them later, and never earlier.
  const watched = await harvest(page, 'watch')
  expect(watched.plates).toBeGreaterThanOrEqual(840)
  expect(watched.rate).toBe(1)
  await expect(motion(page).locator('[data-paper]')).toHaveCount(0, { timeout: 15_000 })
  for (const how of ['tap', 'next'] as const) {
    const { plates, rate } = await harvest(page, how)
    expect(plates).toBeLessThan(10_000)
    expect(rate).toBeGreaterThan(1)
    await expect(motion(page).locator('[data-paper]')).toHaveCount(0, { timeout: 15_000 })
  }
})

test('the victory ends with any key', async ({ page }) => {
  test.setTimeout(60_000)
  await open(page)
  await play(page, 'victoria')
  await expect(motion(page).locator('[data-motion=victory]')).toBeAttached()
  await page.keyboard.press('Shift')
  await expect(motion(page).locator('[data-motion=victory]')).toHaveCount(0, { timeout: 4000 })
})

test('with reduced motion no card moves', async ({ page }) => {
  test.setTimeout(60_000)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await open(page)
  await play(page, 'trato')
  await play(page, 'cosecha')
  await expect.poll(async () => (await filmed(page)).length).toBeGreaterThan(0)
  expect((await filmed(page)).filter(({ motion }) => motion === 'card')).toEqual([])
})

/** The lesson at its first roll, on the 3D table. */
async function openLesson(page: Page) {
  // Small, because the processor draws every point of it.
  await page.setViewportSize({ width: 480, height: 640 })
  await page.goto('/aprender?paso=6')
  const board = page.getByRole('region', { name: t.board.label })
  await expect(board).toHaveAttribute('data-view', 'low', { timeout: 25_000 })
  await expect(page.locator('canvas')).toBeVisible({ timeout: 25_000 })
  await expect(page.getByText(t.board.view.loading)).toHaveCount(0, { timeout: 25_000 })
  await film(page)
}
const lessonStep = (step: number) => t.tutorial.step(step, 26)

test('the lesson throws the same dice, and speaks of them when they were read', async ({
  page,
}) => {
  test.setTimeout(60_000)
  await openLesson(page)
  const { roll } = t.status.turn
  const papers = motion(page).locator('[data-paper]')
  const watched = await throwInLesson(page, roll, 'watch', lessonStep(7))
  // The dice rest after 850 ms, and what the land gives lies there 838 ms later.
  expect(watched.ms).toBeGreaterThanOrEqual(1680)
  expect(watched.waits).toEqual([true, true])
  const seen = await filmed(page)
  expect(seen.map(({ motion }) => motion)).toEqual(expect.arrayContaining(['dice', 'gain']))
  expect(seen.find(({ motion }) => motion === 'dice')?.values).toBe('2,3')
  await expect(papers).toHaveCount(0, { timeout: 15_000 })
})

test('a tap ends the wait of the lesson, and back leaves nothing on the 3D table', async ({
  page,
}) => {
  test.setTimeout(60_000)
  await openLesson(page)
  const { roll } = t.status.turn
  const papers = motion(page).locator('[data-paper]')
  const back = page.getByRole('button', { name: t.tutorial.back, exact: true })
  const { waits } = await throwInLesson(page, roll, 'tap', lessonStep(7))
  expect(waits).toEqual([true, false])
  await expect(papers).toHaveCount(0, { timeout: 15_000 })

  await back.click()
  await throwInLesson(page, roll, { press: t.tutorial.back }, lessonStep(6))
  await expect(papers).toHaveCount(0)
  await expect(page.getByRole('button', { name: roll, exact: true })).toBeEnabled()
})

test('with reduced motion the lesson on the 3D table goes on at once', async ({ page }) => {
  test.setTimeout(60_000)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await openLesson(page)
  const { waits } = await throwInLesson(page, t.status.turn.roll, 'watch', lessonStep(7))
  expect(waits).toEqual([false, false])
  expect((await filmed(page)).filter(({ motion }) => motion === 'card')).toEqual([])
})
