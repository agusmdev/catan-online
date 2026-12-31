/** The board component on its developer page: what it draws and says. */
import { t } from '../src/i18n/es'
import { test, expect, type Locator, type Page } from './fixtures'

const SIZES = [
  { width: 360, height: 740 },
  { width: 768, height: 1024 },
  { width: 1440, height: 900 },
]

const board = (page: Page) => page.getByRole('region', { name: t.board.label })

/** Boxes on screen of the sprites whose name starts like this, without their shadows. */
async function boxesOf(page: Page, name: string) {
  const images = board(page).locator(`[data-sprite^="${name}"]:not([data-sprite$="-shadow"])`)
  await expect(images.first()).toBeVisible()
  return images.evaluateAll(found =>
    found.map(image => {
      const { left, top, right, bottom } = image.getBoundingClientRect()
      return { left, top, right, bottom }
    })
  )
}

for (const size of SIZES) {
  test(`the island with its nine ports fits at ${size.width} px`, async ({ page }) => {
    await page.setViewportSize(size)
    await page.goto('/dev/tablero')
    const frame = await board(page).boundingBox()
    if (!frame) throw new Error('the board has no size')

    const ships = await boxesOf(page, 'ports/ship-')
    expect(ships).toHaveLength(9)
    for (const ship of ships) {
      expect(ship.left).toBeGreaterThanOrEqual(frame.x)
      expect(ship.right).toBeLessThanOrEqual(frame.x + frame.width)
      expect(ship.top).toBeGreaterThanOrEqual(frame.y)
      expect(ship.bottom).toBeLessThanOrEqual(frame.y + frame.height)
    }
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth
    )
    expect(overflow).toBeLessThanOrEqual(0)
  })
}

test('every position paints its sprites from files that exist', async ({ page }) => {
  for (const [position, pieces] of [
    ['beginner', 16],
    ['late', 65],
    ['empty', 0],
  ] as const) {
    await page.goto(`/dev/tablero?position=${position}`)
    await expect(board(page).locator('[data-sprite^="tiles/"]')).toHaveCount(19)
    await expect(board(page).locator('[data-piece]:not([data-piece="robber"])')).toHaveCount(pieces)
    const files = await board(page)
      .locator('[data-sprite]')
      .evaluateAll(sprites => [
        ...new Set(sprites.map(sprite => getComputedStyle(sprite).backgroundImage.slice(5, -2))),
      ])
    expect(files.length).toBeGreaterThan(0)
    for (const file of files) expect((await page.request.get(file)).ok(), file).toBe(true)
  }
})

test('the board is described in words', async ({ page }) => {
  await page.goto('/dev/tablero')
  const words = board(page).getByRole('listitem')
  await expect(words.filter({ hasText: 'Fila 1' })).toHaveText(
    'Fila 1: desierto con el ladrón, sembrado 8 y pasto 11.'
  )
  await expect(words.filter({ hasText: 'puerto 2:1 de lana' })).toHaveText(
    'Camino entre sembrado 8 y mar, al noreste, con puerto 2:1 de lana.'
  )
  await expect(words.filter({ hasText: 'Poblado rojo' }).first()).toHaveText(
    'Poblado rojo. Encrucijada entre sembrado 8, pasto 11 y bosque 4.'
  )
  await expect(words.filter({ hasText: 'carreteras naranjas' })).toContainText(
    '2 carreteras naranjas.'
  )

  // Roads that touch are one stretch, the longest first. Each road is there for who asks.
  await page.getByLabel(t.board.dev.position).selectOption('late')
  const red = words.filter({ hasText: 'carreteras rojas' })
  await expect(red.getByText(/^Tramo de/)).toHaveText([
    /^Tramo de 4\. Puntas: entre sembrado 8, pasto 11 y mar, con puerto 2:1 de lana; entre desierto, sembrado 8 y pasto 3; entre pasto 3, bosque 4 y cerro 12\./,
    /^Tramo de 2\. Puntas: entre sembrado 2, cerro 9 y montaña 6; entre montaña 6 y mar, al suroeste, con puerto 3:1\./,
  ])
  const roads = red.locator('li').filter({ hasText: /^Camino entre/ })
  await expect(roads.first()).toBeHidden()
  await red.getByText(t.board.description.eachRoad).first().dispatchEvent('click')
  await expect(roads.filter({ visible: true })).toHaveCount(4)

  await page.getByLabel(t.board.dev.position).selectOption('empty')
  await expect(board(page)).toContainText(t.board.description.noPieces)
})

// ---- Choosing a place ----

const status = (page: Page) => page.getByRole('status')
const place = (page: Page, name: string) => page.getByRole('button', { name, exact: true })

/** The middle of an element once it has stopped moving. */
async function middleOf(element: Locator) {
  const middle = async () => {
    const box = await element.boundingBox()
    if (!box) throw new Error('not on screen')
    return { x: box.x + box.width / 2, y: box.y + box.height / 2 }
  }
  // Not measured here: the first try comes at once, and a board that is about to move looks still.
  let last = { x: 0, y: 0 }
  await expect(async () => {
    const before = last
    last = await middle()
    expect(Math.hypot(last.x - before.x, last.y - before.y)).toBeLessThan(0.5)
  }).toPass({ intervals: [100] })
  return last
}
const apart = (a: { x: number; y: number }, b: { x: number; y: number }) =>
  Math.hypot(a.x - b.x, a.y - b.y)

const CORNER = 'Encrucijada entre desierto, cerro 9 y pasto 11'
const NEIGHBOUR = 'Encrucijada entre desierto, bosque 3 y pasto 11'

for (const size of SIZES) {
  test.describe(`at ${size.width} px`, () => {
    test.use({ viewport: size, hasTouch: true })

    test('a finger chooses the nearest corner, and the piece is placed there', async ({ page }) => {
      await page.goto('/dev/tablero?position=empty&offer=corners')
      const before = await middleOf(place(page, CORNER))
      const spacing = apart(before, await middleOf(place(page, NEIGHBOUR)))

      // A finger is seldom exact.
      await page.touchscreen.tap(before.x - 6, before.y + 7)
      await expect(status(page)).toHaveText(t.board.dev.picked(CORNER))
      await expect(place(page, CORNER)).toHaveAttribute('aria-pressed', 'true')

      // Now the neighbour is a finger away or more, so a second tap can correct the first.
      const chosen = await middleOf(place(page, CORNER))
      const neighbour = await middleOf(place(page, NEIGHBOUR))
      expect(apart(chosen, neighbour)).toBeGreaterThanOrEqual(44)
      await page.touchscreen.tap(neighbour.x, neighbour.y)
      await expect(status(page)).toHaveText(t.board.dev.picked(NEIGHBOUR))

      await page.getByRole('button', { name: t.board.dev.place }).tap()
      // It is offered again, now for a city.
      const cities = board(page).getByRole('group', { name: 'Lugares para una ciudad' })
      await expect(cities.getByRole('button', { name: NEIGHBOUR, exact: true })).toBeVisible()
      await expect(board(page).getByRole('listitem').filter({ hasText: 'azul' })).toHaveText(
        `Poblado azul. ${NEIGHBOUR}.`
      )
      // The board goes back to where the player was looking.
      const other = place(page, 'Encrucijada entre bosque 10, desierto y cerro 9')
      await expect
        .poll(async () => apart(await middleOf(place(page, CORNER)), await middleOf(other)))
        .toBeCloseTo(spacing, 0)
    })

    test('the mouse chooses edges and hexes', async ({ page }) => {
      await page.goto('/dev/tablero?position=beginner&offer=edges')
      const edge = 'Camino entre sembrado 8 y pasto 11'
      const at = await middleOf(place(page, edge))
      await page.mouse.click(at.x + 3, at.y)
      await expect(status(page)).toHaveText(t.board.dev.picked(edge))

      await page.getByLabel(t.board.dev.offer).selectOption('hexes')
      await place(page, 'cerro 12').click()
      await expect(status(page)).toHaveText(t.board.dev.picked('cerro 12'))
      await page.getByRole('button', { name: t.board.dev.place }).click()
      await expect(board(page)).toContainText('cerro 12 con el ladrón')
    })
  })
}

test('only offered places react', async ({ page }) => {
  await page.goto('/dev/tablero?position=late&offer=corners')
  const [robber] = await boxesOf(page, 'pieces/robber')
  // On the number of a hex, far from every corner.
  await page.mouse.click(robber.left - 40, (robber.top + robber.bottom) / 2)
  await expect(status(page)).toHaveText('')
  await expect(place(page, 'Encrucijada entre bosque 11, pasto 5 y bosque 8')).toHaveCount(0)

  await page.getByLabel(t.board.dev.offer).selectOption('none')
  await expect(board(page).getByRole('group', { name: /^Lugares/ })).toHaveCount(0)
})

test('the keyboard chooses a place and moves the board', async ({ page }) => {
  await page.goto('/dev/tablero?position=empty&offer=corners')
  const first = place(page, 'Encrucijada entre pasto 8 y mar, al norte, con puerto 3:1')
  const at = await middleOf(first)
  await first.focus()
  await page.keyboard.press('+')
  expect((await middleOf(first)).y).not.toBeCloseTo(at.y, 0)
  await page.keyboard.press('0')
  expect(apart(await middleOf(first), at)).toBeLessThan(1)

  // From the top of the board down, left to right.
  await page.keyboard.press('ArrowRight')
  await expect(
    place(page, 'Encrucijada entre sembrado 4 y mar, al norte, con puerto 2:1 de cereales')
  ).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(status(page)).toContainText('sembrado 4')

  // Up and down take the nearest one, and the whole group is one stop of the Tab key.
  await page.keyboard.press('ArrowDown')
  await page.keyboard.press('ArrowUp')
  await page.keyboard.press('Home')
  await expect(first).toBeFocused()
  await page.keyboard.press('ArrowUp')
  await expect(first).toBeFocused()
  await page.keyboard.press('Tab')
  await expect(page.getByRole('button', { name: t.board.zoom.in })).toBeFocused()
  // Coming back leads to the chosen place.
  await page.keyboard.press('Shift+Tab')
  await expect(
    place(page, 'Encrucijada entre sembrado 4 y mar, al norte, con puerto 2:1 de cereales')
  ).toBeFocused()
})

test('up close, the zoom buttons never cover the place with the focus', async ({ page }) => {
  await page.setViewportSize({ width: 768, height: 700 })
  await page.goto('/dev/tablero?position=empty&offer=corners')
  const places = page.locator('[data-target]')
  await places.first().focus()
  for (let step = 0; step < 6; step++) await page.keyboard.press('+')
  const covered: (string | null)[] = []
  // From the second one: the zoom has moved the first out of view.
  for (let left = (await places.count()) - 1; left > 0; left--) {
    await page.keyboard.press('Tab')
    covered.push(
      await page.evaluate(() => {
        const place = document.activeElement!
        const { x, y, width, height } = place.getBoundingClientRect()
        const top = document.elementFromPoint(x + width / 2, y + height / 2)
        return top === place ? null : place.getAttribute('aria-label')
      })
    )
  }
  expect(covered.length).toBeGreaterThan(40)
  expect(covered.filter(name => name !== null)).toEqual([])
})

// ---- Zoom and pan ----

test.describe('zoom and pan', () => {
  test.use({ viewport: SIZES[2] })

  test('the wheel zooms where the mouse is, and a drag pans without choosing', async ({ page }) => {
    await page.goto('/dev/tablero?position=empty&offer=corners')
    const corner = place(page, CORNER)
    const start = await middleOf(corner)
    const width = async () => (await corner.boundingBox())?.width ?? 0
    const fitted = await width()

    await page.mouse.move(start.x, start.y)
    await page.mouse.wheel(0, -240)
    await expect.poll(width).toBeGreaterThan(fitted * 1.4)
    // The page stays centred until it is wider than the screen, so the point may slip a little.
    const zoomed = await middleOf(corner)
    expect(apart(zoomed, start)).toBeLessThan(40)

    await page.mouse.down()
    await page.mouse.move(start.x + 60, start.y + 40, { steps: 6 })
    await page.mouse.up()
    const moved = await middleOf(corner)
    expect(moved.y).toBeGreaterThan(zoomed.y + 30)
    await expect(status(page)).toHaveText('')

    // Wider than the screen, it can be thrown as far as its own edge and no further.
    await page.mouse.wheel(0, -240)
    for (let i = 0; i < 4; i++) {
      await page.mouse.move(400, 500)
      await page.mouse.down()
      await page.mouse.move(1300, 500, { steps: 4 })
      await page.mouse.up()
    }
    await expect
      .poll(async () => Math.abs((await boxesOf(page, 'board/page'))[0].left))
      .toBeLessThan(2)

    await page.getByRole('button', { name: t.board.zoom.all }).click()
    await expect.poll(async () => apart(await middleOf(corner), start)).toBeLessThan(1)
    await expect(page.getByRole('button', { name: t.board.zoom.all })).toBeDisabled()
  })

  test('a close view changes to the sharp files', async ({ page }) => {
    await page.goto('/dev/tablero')
    const tile = board(page).locator('[data-sprite^="tiles/"]').first()
    await expect(tile).toHaveCSS('background-image', /-1x-/)
    await page.getByRole('button', { name: t.board.zoom.in }).click()
    await page.getByRole('button', { name: t.board.zoom.in }).click()
    await expect(tile).toHaveCSS('background-image', /-2x-/)
  })

  test('the island fits again after the screen turns', async ({ page }) => {
    await page.goto('/dev/tablero')
    for (const size of [
      { width: 390, height: 844 },
      { width: 844, height: 390 },
    ]) {
      await page.setViewportSize(size)
      await expect(async () => {
        for (const ship of await boxesOf(page, 'ports/ship-')) {
          expect(ship.left).toBeGreaterThanOrEqual(0)
          expect(ship.right).toBeLessThanOrEqual(size.width)
          expect(ship.bottom).toBeLessThanOrEqual(size.height)
        }
      }).toPass()
    }
  })

  test('on a page that scrolls, the wheel scrolls it while the whole island shows', async ({
    page,
  }) => {
    await page.goto('/dev/tablero?scroll=true')
    const [sheet] = await boxesOf(page, 'board/page')
    await page.mouse.move(700, 500)
    await page.mouse.wheel(0, 200)
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(100)
    const [after] = await boxesOf(page, 'board/page')
    expect(after.right - after.left).toBeCloseTo(sheet.right - sheet.left, 0)

    await page.getByRole('button', { name: t.board.zoom.in }).click()
    await expect
      .poll(async () => {
        const [closer] = await boxesOf(page, 'board/page')
        return closer.right - closer.left
      })
      .toBeGreaterThan((sheet.right - sheet.left) * 1.3)
    const scrolled = await page.evaluate(() => window.scrollY)
    await page.mouse.move(700, 400)
    await page.mouse.wheel(0, -100)
    await expect(page.getByRole('button', { name: t.board.zoom.out })).toBeEnabled()
    expect(await page.evaluate(() => window.scrollY)).toBe(scrolled)
  })
})
