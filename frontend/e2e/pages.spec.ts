/**
 * The pages outside the game as places of the hall. With sample data at /dev/paginas, so that each one
 * can be seen full and in both lights.
 */
import { expect, test, type Page } from './fixtures'
import { t } from '../src/i18n/es'

const SAMPLES = ['inicio', 'casa', 'nuevo', 'sala', 'invitado']
const SIZES = [
  [360, 740],
  [844, 390],
  [1440, 900],
] as const

/** Pictures on the page that have no file behind them. */
const broken = (page: Page) =>
  page.evaluate(() =>
    [...document.images]
      .filter(picture => picture.checkVisibility() && picture.complete && !picture.naturalWidth)
      .map(picture => picture.currentSrc)
  )
const overflow = (page: Page) =>
  page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)

for (const mode of ['light', 'dark'] as const) {
  test(`every page has its place in the hall (${mode})`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: mode })
    for (const sample of SAMPLES) {
      await page.goto(`/dev/paginas?page=${sample}`)
      await expect(page.getByRole('main').getByRole('heading', { level: 1 })).toBeVisible()
      for (const [width, height] of SIZES) {
        await page.setViewportSize({ width, height })
        expect(await overflow(page), `${sample} at ${width} px`).toBeLessThanOrEqual(0)
        await expect.poll(() => broken(page), { message: `${sample} at ${width} px` }).toEqual([])
      }
    }
  })
}

test('in the room chair and portrait have the colour of who sits there, also of a bot', async ({
  page,
}) => {
  await page.goto('/dev/paginas?page=sala')
  for (const colour of ['blue', 'red', 'orange']) {
    const chair = page.locator('span').filter({
      has: page.locator(`xpath=./img[contains(@src, "chair-${colour}")]`),
    })
    await expect(chair, colour).toHaveCount(1)
    const isFramed = await chair.evaluate((element, colour) => {
      const token = document.createElement('i')
      token.style.color = `var(--color-player-${colour})`
      document.body.append(token)
      const { color } = getComputedStyle(token)
      token.remove()
      return [...element.querySelectorAll('*')].some(part => {
        const { borderTopColor, borderTopWidth } = getComputedStyle(part)
        return borderTopWidth === '4px' && borderTopColor === color
      })
    }, colour)
    expect(isFramed, `the frame of ${colour}`).toBe(true)
  }
})

test('only the picture of the hour is downloaded', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  const files: string[] = []
  page.on('request', request => files.push(request.url()))
  await page.goto('/')
  await expect(page.getByRole('img', { name: t.home.landing.board })).toBeInViewport()
  await page.waitForLoadState('networkidle')
  expect(files.filter(url => /table-(wide|tall)-night/.test(url))).toHaveLength(1)
  expect(files.filter(url => /-day-\d+\.webp/.test(url))).toEqual([])
})
