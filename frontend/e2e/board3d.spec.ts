/**
 * The table in 3D, in its low level: these browsers draw it with the processor, so there are few
 * tests here and each one does a lot. Everything else about the board is in the specs of the flat one.
 */
import { t } from '../src/i18n/es'
import { termWords } from '../src/i18n/terms'
import { BOARD_VIEW_KEY, BOARD_VIEW_MEASURED_KEY } from '../src/types/board-view'
import {
  expect,
  gamePage,
  isReady,
  playStep,
  registerUser,
  startGame,
  test,
  type Locator,
  type Page,
} from './fixtures'
import { deal, draw, giveCards } from './support/game-state'

test.use({ boardView: 'low' })

const board = (page: Page) => page.getByRole('region', { name: t.board.label })
const places = (page: Page) => board(page).getByRole('group', { name: /^Lugares/ })
const status = (page: Page) => page.getByRole('status').first()
/** The first picture of the table is on screen. The last details of the hall come later. */
const drawn = async (page: Page) => {
  await expect(page.locator('canvas')).toBeVisible({ timeout: 40_000 })
  await expect(page.getByText(t.board.view.loading)).toHaveCount(0)
}

test('a turn on the 3D table: the robber, the dice and a road', async ({ api, loginAs }) => {
  // Seconds for each step, where the processor draws and others need it too.
  test.setTimeout(170_000)
  const users = [await registerUser(api), await registerUser(api), await registerUser(api)]
  const game = await startGame(api, users)
  // Who begins, and the cards of a hand: dice decide them. No place is offered at the start, because
  // the table comes only when nobody chooses one: loading3d.spec.ts. The knight then asks for one.
  deal(game, state => {
    const bought = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
    const turn = { number: 1, first: 0, active: 0, development_played: false, bought }
    state.phase = { type: 'roll', turn } as never
    draw(state, 'knight', 1)
    state.players[0].development.knight = 1
    giveCards(state, 0, 1)
  })

  const page = await loginAs(users[0])
  await page.setViewportSize({ width: 400, height: 560 })
  // The others look at the flat board: what they see of the move comes from the server.
  const viewer = await loginAs(users[1])
  await viewer.goto('/robots.txt')
  await viewer.evaluate(key => window.localStorage.setItem(key, 'flat'), BOARD_VIEW_KEY)
  for (const each of [page, viewer]) await each.goto(`/partida/${game}`)
  await expect(board(viewer)).not.toHaveAttribute('data-view')
  await expect(board(page)).toHaveAttribute('data-view', 'low', { timeout: 25_000 })
  await drawn(page)

  // With the keyboard: a click of Playwright waits for two pictures in which nothing moves.
  const { places: offered, placePiece, roll, end } = gamePage(page)
  const place = async (target: Locator) => {
    await target.press('Enter')
    await expect(target).toHaveAttribute('aria-pressed', 'true')
    await placePiece.press('Enter')
  }
  await page.getByRole('button', { name: t.game.screen.actions.cards(1) }).press('Enter')
  const knight = t.hand.development.playNamed('knight')
  await page.getByRole('button', { name: knight, exact: true }).press('Enter')
  await page
    .getByRole('dialog', { name: t.hand.play.title('knight') })
    .getByRole('button', { name: t.hand.development.play })
    .press('Enter')
  const hex = await offered.first().getAttribute('aria-label')
  await place(offered.first())
  for (const each of [page, viewer]) {
    await expect(board(each)).toContainText(t.board.description.blocked(hex ?? ''))
  }

  // The rest until the turn is free: maybe a theft, the dice, and after a 7 the robber again.
  await expect(async () => {
    if (await isReady(roll)) await roll.press('Enter', { timeout: 1000 })
    else await playStep(page, () => end.isVisible())
    expect(await isReady(end)).toBe(true)
  }).toPass({ timeout: 45_000 })

  // On the board of the beginners' game everybody has two roads.
  const third = `3 ${termWords.road.many}`
  await expect(board(viewer)).not.toContainText(third)
  await page.getByRole('button', { name: t.game.screen.actions.build, exact: true }).click()
  await page.getByRole('button', { name: t.hand.buy.actionNamed('road'), exact: true }).click()
  await place(offered.first())
  for (const each of [page, viewer]) await expect(board(each)).toContainText(third)
  // All of it in 3D: the page did not end on the flat board.
  await expect(board(page)).toHaveAttribute('data-view', 'low')
})

test('a click beside a place chooses it, and the keyboard reaches all of them', async ({
  page,
}) => {
  // At its end it waits up to 25 s for all of the table.
  test.setTimeout(60_000)
  await page.setViewportSize({ width: 480, height: 640 })
  // The camera then jumps to where it goes: one picture to draw, not all those on the way.
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/dev/tablero3d?position=empty&offer=corners&level=low')
  await drawn(page)
  const offered = places(page).getByRole('button')
  await expect(offered).toHaveCount(54)

  const place = offered.nth(20)
  const name = await place.getAttribute('aria-label')
  const box = await place.boundingBox()
  if (!box) throw new Error('not on screen')
  await page.mouse.click(box.x + box.width / 2 + 3, box.y + box.height / 2 + 3)
  await expect(status(page)).toHaveText(t.board.dev.picked(name ?? ''))

  // From there the arrow goes on in reading order, and Enter chooses.
  await place.focus()
  await page.keyboard.press('ArrowRight')
  const next = offered.nth(21)
  await expect(next).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(next).toHaveAttribute('aria-pressed', 'true')

  // Closer, and back to the whole island.
  const width = async () => (await next.boundingBox())?.width ?? 0
  const before = await width()
  await page.keyboard.press('+')
  await expect.poll(width).toBeGreaterThan(before * 1.2)
  await page.keyboard.press('0')
  await expect.poll(async () => Math.abs((await width()) - before)).toBeLessThan(1)

  // All of the table arrives, however the player hurries.
  await expect(page.locator('[data-ready=true]')).toBeVisible({ timeout: 25_000 })
})

test('up close, the place with the focus is in the picture and clear of the zoom buttons', async ({
  page,
}) => {
  test.setTimeout(60_000)
  // Small: fewer points to draw, and the buttons take more of it.
  await page.setViewportSize({ width: 480, height: 480 })
  // The camera then jumps, so each place is where it stays.
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/dev/tablero3d?position=late&offer=edges&level=low')
  // The places are there before the first picture, and nothing here needs one.
  const offered = places(page).getByRole('button')
  await expect(offered.last()).toBeAttached({ timeout: 25_000 })
  await offered.first().focus()
  // One real key: each can wait for a picture, and those are slow here.
  await page.keyboard.press('End')
  await expect(offered.last()).toBeFocused()
  // Then as close as it goes, and to all of them, without a picture between: the camera has jumped
  // when the key or the focus is there. The test before this one presses the keys.
  const walk = await offered.evaluateAll(all => {
    const nearer = () => new KeyboardEvent('keydown', { key: '+', bubbles: true, cancelable: true })
    for (let step = 0; step < 6; step++) document.activeElement!.dispatchEvent(nearer())
    const lost: (string | null)[] = []
    let hidden = 0
    const isClear = (place: Element) => {
      const { x, y, width, height } = place.getBoundingClientRect()
      const top = document.elementFromPoint(x + width / 2, y + height / 2)
      return !!top?.closest('[data-target]')
    }
    for (const place of all as HTMLElement[]) {
      if (!isClear(place)) hidden++
      place.focus({ preventScroll: true })
      // Only a focus that shows moves the camera, as one that a key has moved.
      if (!place.matches(':focus-visible') || !isClear(place)) {
        lost.push(place.getAttribute('aria-label'))
      }
    }
    return { count: all.length, hidden, lost }
  })
  expect(walk.count).toBeGreaterThan(20)
  // Many were out of the picture or under a button until their turn came.
  expect(walk.hidden).toBeGreaterThan(5)
  expect(walk.lost).toEqual([])
})

test('without its graphics card the game goes on, flat', async ({ page }) => {
  test.setTimeout(75_000)
  await page.goto('/dev/construir?moment=main')
  await expect(board(page)).toHaveAttribute('data-view', 'low', { timeout: 25_000 })
  await drawn(page)
  await page.getByRole('button', { name: t.game.piece.road, exact: true }).press('Enter')
  await expect(gamePage(page).places.first()).toBeVisible()
  await board(page)
    .locator('canvas')
    .evaluate((canvas: HTMLCanvasElement) => {
      canvas.getContext('webgl2')?.getExtension('WEBGL_lose_context')?.loseContext()
    })
  await expect(page.getByText(t.board.view.failed)).toBeVisible({ timeout: 20_000 })
  await expect(board(page).locator('[data-sprite^="tiles/"]')).toHaveCount(19)
  await gamePage(page).places.first().press('Enter')
  await expect(gamePage(page).placePiece).toBeVisible()
})

test.describe('who chose the flat board', () => {
  test.use({ boardView: 'flat', viewport: { width: 360, height: 740 } })

  test('never starts the graphics card, also after it was measured', async ({ page }) => {
    const models: string[] = []
    page.on('request', request => {
      if (/\.glb$|\/Board3D/.test(request.url())) models.push(request.url())
    })
    await page.goto('/')
    // An earlier visit measured this device. Then this page writes down who asks for 3D.
    await page.evaluate(key => {
      window.localStorage.setItem(key, JSON.stringify({ card: 'A card', drawn: 'medium' }))
      const real = HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, ...asked) {
        if (asked[0].startsWith('webgl')) document.documentElement.dataset.asked3d = 'yes'
        return Reflect.apply(real, this, asked)
      } as typeof real
    }, BOARD_VIEW_MEASURED_KEY)
    // Without a new load, which would forget it.
    await page.getByRole('link', { name: t.tutorial.enter }).click()
    await expect(board(page).locator('[data-sprite^="tiles/"]')).toHaveCount(19)
    const root = page.locator('html')
    await expect(root).not.toHaveAttribute('data-asked3d')

    // Who asks for what suits the device does start it: so this test would have seen it.
    await page.getByRole('button', { name: t.board.view.open }).click()
    await page.getByRole('radio', { name: t.board.view.options.auto }).check()
    await expect(root).toHaveAttribute('data-asked3d', 'yes')
    expect(models).toEqual([])
  })
})
