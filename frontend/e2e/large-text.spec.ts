/**
 * For people who read with large text: nothing runs off, nothing covers what they need, and every
 * place on the board can be tapped. The components on their own are in design.spec.ts.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import { createRoom, expect, test, type Page } from './fixtures'

const setText = (page: Page, size: string) =>
  page.evaluate(value => {
    document.documentElement.style.fontSize = value
  }, size)

/** What sticks out of its panel or of the window, and pictures out of shape. */
const faults = (page: Page) =>
  page.evaluate(() => {
    const found: string[] = []
    // A small button has a larger touch area in ::after. Nobody sees it, so it cuts no words.
    const sheet = new CSSStyleSheet()
    sheet.replaceSync('a::after, button::after { content: none !important }')
    document.adoptedStyleSheets.push(sheet)
    for (const element of document.querySelectorAll('header *, main *')) {
      if (element.closest('.sr-only, svg') || !element.checkVisibility()) continue
      const { left, right, width, height } = element.getBoundingClientRect()
      if (width === 0) continue
      const name = `${element.tagName} ${element.textContent?.slice(0, 30)}`
      const panel = element.closest('.surface-vellum')?.getBoundingClientRect()
      const [from, to] = panel ? [panel.left, panel.right] : [0, window.innerWidth]
      // The painted board of the landing page may go over the edge.
      const isArt = element.closest('.art') !== null
      if (!isArt && (left < from - 1 || right > to + 1)) found.push(`${name}: sticks out`)
      if (element.scrollWidth > element.clientWidth + 1 && element.matches('a, button, h1, h2, h3'))
        found.push(`${name}: cut`)
      if (element instanceof HTMLImageElement && getComputedStyle(element).objectFit === 'fill') {
        const shape = element.offsetWidth / element.offsetHeight
        const own = element.naturalWidth / element.naturalHeight
        if (element.naturalWidth && Math.abs(shape / own - 1) > 0.05 && height > 0)
          found.push(`${element.src.split('/').at(-1)}: out of shape`)
      }
    }
    document.adoptedStyleSheets.pop()
    return [...new Set(found)]
  })

for (const path of ['/', '/login', '/register']) {
  test(`${path} with text at 200%`, async ({ page }) => {
    await page.goto(path)
    for (const [width, height] of [
      [360, 740],
      [844, 390],
      [768, 1024],
      [1440, 900],
    ]) {
      await page.setViewportSize({ width, height })
      await setText(page, '200%')
      await expect.poll(() => faults(page), { message: `at ${width} px` }).toEqual([])
      if (path === '/') {
        const avatars = page.locator('main span:has(> .art)')
        for (const avatar of await avatars.all()) {
          expect((await avatar.boundingBox())?.width).toBeGreaterThanOrEqual(44)
        }
      }
    }
    if (path !== '/login') return
    await page.setViewportSize({ width: 360, height: 740 })
    const [forgot, next] = [t.auth.login.forgot, t.auth.login.noAccount].map(text =>
      page.getByText(text)
    )
    const above = (await forgot!.boundingBox())!
    // The words themselves, which could be taller than their box.
    const words = await forgot!.evaluate(element => element.scrollHeight)
    expect(above.y + words).toBeLessThanOrEqual((await next!.boundingBox())!.y + 1)
  })
}

test('the header has the whole name, and a select its whole choice', async ({
  api,
  user,
  authedPage: page,
}) => {
  const room = await createRoom(api, user)
  await page.goto(`/sala/${room.room_id}`)
  const time = page.getByLabel(t.room.settings.time.label)
  await expect(time).toBeVisible()
  await setText(page, '200%')
  for (const width of [360, 768]) {
    await page.setViewportSize({ width, height: 800 })
    await expect.poll(() => faults(page), { message: `at ${width} px` }).toEqual([])
    const room = await time.evaluate((element: HTMLSelectElement) => {
      const style = getComputedStyle(element)
      const brush = document.createElement('canvas').getContext('2d')!
      brush.font = style.font
      const words = brush.measureText(element.selectedOptions[0]!.text).width
      return (
        element.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight) - words
      )
    })
    expect(room).toBeGreaterThanOrEqual(0)
  }
})

test.describe('placing a piece', () => {
  test.use({ hasTouch: true })
  const read = (path: string) =>
    JSON.parse(
      readFileSync(
        fileURLToPath(new URL(`../../contracts/examples/${path}.json`, import.meta.url)),
        'utf8'
      )
    )

  /** The game page where the first settlement goes on the board. */
  async function open(page: Page) {
    const snapshot = read('socket/ServerMessage/seat_snapshot')
    const view = read('engine/View/setup_settlement')
    const players = snapshot.players.slice(0, view.public.players.length)
    const script = [
      { type: 'token', token: 'one' },
      { type: 'follow', target: { type: 'game', game_id: snapshot.game_id } },
      { type: 'opened' },
      { type: 'message', message: read('socket/ServerMessage/welcome') },
      { type: 'message', message: { ...snapshot, view, players } },
    ]
    await page.goto('/dev/partida')
    await page.getByLabel(t.connection.dev.script).fill(JSON.stringify(script))
    await page.getByRole('button', { name: t.connection.dev.show }).click()
  }

  /** The places that a finger cannot reach. The game itself has to scroll the board into view. */
  const covered = (page: Page) =>
    page.evaluate(() => {
      const board = document.querySelector('[data-table="board"]')!
      return [...board.querySelectorAll('[data-target]')].filter(place => {
        const { x, y, width, height } = place.getBoundingClientRect()
        const top = document.elementFromPoint(x + width / 2, y + height / 2)
        return !top?.closest('[data-target]') || !board.contains(top)
      }).length
    })

  /** The words of the bar about the place that was tried. For a screen reader its name follows. */
  const question = (page: Page) =>
    page.locator('p[role=status]').filter({ hasText: t.placing.trial.settlement })

  for (const [width, height] of [
    [360, 740],
    [360, 640],
    [844, 390],
    [667, 375],
    [768, 1024],
  ]) {
    test(`every place can be tapped at ${width}x${height}, whatever the text`, async ({ page }) => {
      await page.setViewportSize({ width, height })
      await open(page)
      const places = page
        .getByRole('group', { name: t.board.places('settlement') })
        .getByRole('button')
      await expect(places).not.toHaveCount(0)
      for (const size of ['100%', '125%', '150%', '200%']) {
        await setText(page, size)
        await expect.poll(() => covered(page), { message: size }).toBe(0)
      }
      // At 200%: choose one, and the bar has all its words, and its buttons, on screen.
      const { x, y, width: wide, height: high } = (await places.last().boundingBox())!
      await page.touchscreen.tap(x + wide / 2, y + high / 2)
      await expect(places.and(page.locator('[aria-pressed="true"]'))).toHaveCount(1)
      const confirm = page.getByRole('button', { name: t.placing.confirmHere.settlement })
      await expect(confirm).toBeInViewport({ ratio: 1 })
      await expect(question(page)).toBeInViewport({ ratio: 1 })
      const board = (await page.locator('[data-table="board"]').boundingBox())!
      expect(board.height).toBeGreaterThanOrEqual(230)
    })
  }

  // Here only with normal text: with large text the player comes closer with two fingers.
  for (const [width, height] of [
    [667, 375],
    [568, 320],
    [320, 568],
  ]) {
    test(`nothing covers a place on a small phone at ${width}x${height}`, async ({ page }) => {
      await page.setViewportSize({ width, height })
      await open(page)
      await expect(page.locator('[data-target]')).not.toHaveCount(0)
      await expect.poll(() => covered(page)).toBe(0)
      const place = page.locator('[data-target]').nth(20)
      await place.press('Enter')
      const confirm = page.getByRole('button', { name: t.placing.confirmHere.settlement })
      await expect(confirm).toBeInViewport({ ratio: 1 })
      await expect(question(page)).toBeInViewport({ ratio: 1 })
    })
  }
})
