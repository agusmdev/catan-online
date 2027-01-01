/**
 * The game screen as a table, on the developer page that shows it in every important moment:
 * nothing that lies on it covers the island, and what a player needs is in the window.
 */
import { type Page, test, expect, gamePage } from './fixtures'
import { t } from '../src/i18n/es'

const text = t.game.screen
const SIZES = [
  [360, 740],
  [844, 390],
  [768, 1024],
  [1440, 900],
] as const

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const open = (page: Page, moment: string) => page.goto(`/dev/mesa3d?momento=${moment}`)

test('the page leads to every moment', async ({ page }) => {
  await page.goto('/dev/mesa3d')
  await page.getByRole('link', { name: t.dev.table3d.moments.turno }).click()
  await expect(page).toHaveURL(/momento=turno/)
  await expect(page.getByRole('region', { name: t.board.label })).toBeVisible()
})

for (const [width, height] of SIZES) {
  test(`nothing covers a place for the robber at ${width}x${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height })
    await open(page, 'ladron')
    const places = page.locator('[data-target]')
    await expect(places.first()).toBeVisible()
    const covered = () =>
      places.evaluateAll(
        found =>
          found.filter(place => {
            const { x, y, width, height } = place.getBoundingClientRect()
            const top = document.elementFromPoint(x + width / 2, y + height / 2)
            return !top?.closest('[data-table=board]')
          }).length
      )
    await expect.poll(covered).toBe(0)
  })
}

for (const [moment, seats] of [
  ['avanzada', ['red', 'blue', 'orange', 'white']],
  ['mirar', null],
] as const) {
  test(`every plate has the colour of its pieces: ${moment}`, async ({ page }) => {
    await open(page, moment)
    for (const [width, height] of SIZES) {
      await page.setViewportSize({ width, height })
      const bands = page.locator('[data-plate] > [data-band]')
      await expect(bands).toHaveCount(4)
      for (const band of await bands.all()) {
        const colour = await band.getAttribute('data-band')
        const seat = Number(await band.locator('..').getAttribute('data-plate'))
        if (seats) expect(colour).toBe(seats[seat])
        const isPainted = await band.evaluate((element, colour) => {
          const token = document.createElement('i')
          token.style.color = `var(--color-player-${colour})`
          document.body.append(token)
          const { color } = getComputedStyle(token)
          token.remove()
          return getComputedStyle(element).backgroundColor === color
        }, colour)
        expect(isPainted, `the band of ${colour}`).toBe(true)
        // Along the plate, and in the window: it is what one looks for first.
        await expect(band).toBeInViewport({ ratio: 1 })
        const [painted, plate] = await Promise.all([
          band.boundingBox(),
          band.locator('..').boundingBox(),
        ])
        expect(painted!.width, `${width}x${height}`).toBeGreaterThan(plate!.width * 0.8)
      }
    }
  })
}

/** Harbours and numbers, in px of the window, with what lies on each. At rest there is nothing. */
const underThings = (page: Page) =>
  page.evaluate(() => {
    const table = document.querySelector<HTMLElement>('[data-table=board]')
    if (!table) return ['not drawn yet']
    const picture = table.querySelector<HTMLElement>('[data-parts]')
    // The 3D table says where its parts are: 54 corners, 19 numbers and 9 harbours.
    const parts: number[][] = picture
      ? JSON.parse(picture.dataset.parts!).slice(54)
      : [...table.querySelectorAll('[data-sprite^="tokens/"], [data-sprite^="ports/ship"]')].map(
          sprite => {
            const { left, top, right, bottom } = sprite.getBoundingClientRect()
            return [left, top, right, bottom]
          }
        )
    if (parts.length < 27) return ['not drawn yet']
    return parts.flatMap(([left, top, right, bottom]) =>
      // Not the very edge: there a drawing has only its shadow.
      [0.2, 0.5, 0.8].flatMap(across =>
        [0.2, 0.5, 0.8].flatMap(down => {
          const [x, y] = [left + (right - left) * across, top + (bottom - top) * down]
          const thing = document.elementFromPoint(x, y)
          if (thing && table.contains(thing) && !thing.closest('[data-board-tools]')) return []
          return [`${Math.round(x)},${Math.round(y)}: ${thing?.closest('[class]')?.className}`]
        })
      )
    )
  })

const WINDOWS = [
  [360, 640],
  [360, 740],
  [390, 844],
  [768, 1024],
  [568, 320],
  [740, 360],
  [800, 500],
  [844, 390],
  [1024, 600],
  [1024, 768],
  [1280, 720],
  [1280, 800],
  [1366, 768],
  [1440, 900],
  [1920, 1080],
] as const

// Not while an offer is open: then the answers hang beside the plates for a moment.
// A few windows for each test: a busy machine takes seconds to lay the table for a new one.
for (const moment of ['turno', 'tirar'] as const) {
  for (const [part, windows] of [
    ['small windows', WINDOWS.slice(0, 8)],
    ['large windows', WINDOWS.slice(8)],
  ] as const) {
    test(`at rest nothing lies on a harbour or a number: ${moment}, ${part}`, async ({ page }) => {
      await open(page, moment)
      for (const [width, height] of windows) {
        await page.setViewportSize({ width, height })
        await expect.poll(() => underThings(page), { message: `${width}x${height}` }).toEqual([])
      }
    })
  }
}

test.describe('on the 3D table', () => {
  test.use({ boardView: 'low' })
  // Each on its own: without a graphics card every new size takes seconds to draw.
  for (const [width, height] of WINDOWS.filter((_, index) => index % 2 === 0)) {
    test(`at rest nothing lies on a harbour or a number at ${width}x${height}`, async ({
      page,
    }) => {
      await page.setViewportSize({ width, height })
      await open(page, 'turno')
      await expect(page.locator('[data-parts]')).toBeAttached({ timeout: 20_000 })
      await expect.poll(() => underThings(page)).toEqual([])
    })
  }

  test('a tablet that is turned gets the view of its new shape', async ({ page }) => {
    const parts = page.locator('[data-parts]')
    // Small ones: each new size is drawn by the processor.
    const wide = { width: 680, height: 600 }
    await page.setViewportSize(wide)
    await open(page, 'turno')
    await expect(parts).toBeAttached({ timeout: 20_000 })
    const seen = (await parts.getAttribute('data-parts'))!
    await page.setViewportSize({ width: 480, height: 680 })
    await expect(parts).not.toHaveAttribute('data-parts', seen)
    await page.setViewportSize(wide)
    await expect(parts).toHaveAttribute('data-parts', seen)
  })
})

test('the costs open while something can be bought, and close by hand for this turn', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, 'turno')
  const costs = page.getByRole('region', { name: t.hand.buy.title })
  await expect(costs).toBeVisible()
  // In words: a bare "×2" did not tell anybody that their roads run out.
  await expect(costs.getByText(/^Te quedan? \d+$/)).toHaveCount(3)
  await costs.getByRole('button', { name: t.common.close }).click()
  await expect(costs).toBeHidden()
  await button(page, text.actions.build).click()
  await expect(costs).toBeVisible()
  await button(page, t.hand.buy.actionNamed('road')).click()
  await expect(costs).toBeHidden()
  await expect(gamePage(page).asks(t.placing.ask.road)).toBeVisible()
})

/**
 * Presses "Construir" just after the costs appear, as somebody does who was already on the way. In the
 * first half second the bar takes no press.
 */
const pressAsTheyAppear = (page: Page) =>
  page.evaluate(build => {
    const early = new MutationObserver(() => {
      const button = [...document.querySelectorAll('button')].find(
        ({ textContent, ariaPressed }) => textContent?.trim() === build && ariaPressed === 'true'
      )
      if (!button) return
      early.disconnect()
      setTimeout(() => {
        button.click()
        document.documentElement.dataset.pressed = 'yes'
      }, 600)
    })
    early.observe(document, { subtree: true, childList: true, attributes: true })
  }, text.actions.build)

test('a press on "Construir" just as the costs open by themselves keeps them open', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/dev/mesa3d')
  const moment = page.getByRole('link', { name: t.dev.table3d.moments.turno })
  await expect(moment).toBeVisible()
  await pressAsTheyAppear(page)
  await moment.click()
  await expect(page.locator('html[data-pressed=yes]')).toBeAttached()
  const costs = page.getByRole('region', { name: t.hand.buy.title })
  await expect(costs).toBeVisible()
  // Later it closes them, as always.
  await expect(async () => {
    await button(page, text.actions.build).click()
    await expect(costs).toBeHidden({ timeout: 500 })
  }).toPass()
})

test('a press on "Construir" just as the costs come back after placing keeps them open', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, 'turno')
  const costs = page.getByRole('region', { name: t.hand.buy.title })
  await costs.getByRole('button', { name: t.common.close }).click()
  // Asked for by hand in this turn.
  await button(page, text.actions.build).click()
  await button(page, t.hand.buy.actionNamed('road')).click()
  await expect(costs).toBeHidden()
  await pressAsTheyAppear(page)
  await button(page, t.placing.cancel).click()
  await expect(page.locator('html[data-pressed=yes]')).toBeAttached()
  await expect(costs).toBeVisible()
})

test('a trade shows each answer on the seat of who gave it', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, 'trato')
  const seat = (name: string) =>
    page
      .getByRole('list', { name: t.status.player.list })
      .getByRole('listitem')
      .filter({ hasText: name })
  await expect(seat('Bruno')).toContainText(t.trade.answers.accepted)
  await expect(seat('Ana (blanco)')).toContainText(t.trade.answers.declined)
})

/** Words that do not fit in their box, on the plates and on the buttons. */
const cutWords = (page: Page, where: string) =>
  page.locator(where).evaluateAll(found =>
    found
      .flatMap(box => [...box.querySelectorAll('*')])
      // The words themselves: the wood of a plate reaches over its box.
      .filter(({ childElementCount, textContent }) => childElementCount === 0 && textContent)
      .filter(({ scrollWidth, clientWidth }) => clientWidth > 1 && scrollWidth > clientWidth + 1)
      .map(({ textContent }) => textContent)
  )

for (const moment of ['trato', 'oferta', 'ausente'] as const) {
  test(`a small laptop has every word on the plates of the rivals: ${moment}`, async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 600 })
    await open(page, moment)
    const plates = '[data-plate]:not(button)'
    await expect(page.locator(plates)).toHaveCount(3)
    await expect.poll(() => cutWords(page, plates)).toEqual([])
  })
}

for (const [width, height] of [
  [360, 740],
  [740, 360],
  [1024, 600],
  [1440, 900],
] as const) {
  test(`whom to steal from is read whole at ${width}x${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height })
    await open(page, 'robar')
    const victims = page.getByRole('group', { name: t.robber.steal.ask }).getByRole('button')
    await expect(victims).toHaveCount(2)
    for (const size of ['100%', '200%']) {
      await page.evaluate(value => (document.documentElement.style.fontSize = value), size)
      const names = `[aria-label="${t.robber.steal.ask}"] button`
      await expect.poll(() => cutWords(page, names), { message: size }).toEqual([])
    }
  })
}

test('on a phone both sides of a new offer are in view', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await open(page, 'turno')
  // The buttons under a finger take no press for a moment after they appear.
  const sheet = page.getByRole('dialog')
  await expect(async () => {
    if (!(await sheet.isVisible())) await button(page, text.actions.trade).click({ timeout: 1000 })
    await expect(sheet).toBeVisible({ timeout: 2000 })
  }).toPass()
  const add = (side: string) => page.getByRole('group', { name: side }).locator('[data-add]')
  const last = add(t.trade.receive).last()
  await expect(last).toBeInViewport({ ratio: 1 })
  // The first card opens the row that takes it back, and what the finger is on does not move.
  const first = add(t.trade.give).first()
  // A click waits until the sheet has come up.
  await first.click({ trial: true })
  const before = (await first.boundingBox())!
  await first.click()
  expect((await first.boundingBox())!.y).toBeCloseTo(before.y, 0)
  const remove = button(page, t.hand.picker.remove('wood')).first()
  await remove.click()
  await expect(remove).toBeHidden()
  await expect(first).toBeFocused()
})

test('on a phone a trade leaves a part of the island in view', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await open(page, 'trato')
  const sheet = page.getByRole('dialog', { name: t.trade.title })
  await expect(sheet).toBeVisible()
  await expect.poll(async () => (await sheet.boundingBox())?.y).toBeGreaterThan(740 * 0.36)
})
