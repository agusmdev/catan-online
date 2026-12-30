/**
 * The opening shot of a game on the 3D table: from a chair in the hall up to the view of the game. How
 * it looks is for eyes; here is that it comes once, ends where the game goes on, and never costs a
 * player anything. In the low level, because these browsers draw with the processor.
 */
import { BOARD_VIEW_PATIENT_KEY } from '../src/types/board-view'
import { t } from '../src/i18n/es'
import { expect, gamePage, registerUser, startGame, test, type Page } from './fixtures'

test.use({ boardView: 'low', viewport: { width: 480, height: 480 } })
// As the other specs of the 3D table: the processor compiles and draws all of it.
test.describe.configure({ timeout: 60_000 })

const board = (page: Page) => page.getByRole('region', { name: t.board.label })
const opening = (page: Page) => page.locator('[data-opening]')

/** What the opening did. Counted in frames of the page, because one can take seconds here. */
interface Shot {
  /** In order: `sits`, `rises`, `over`. Empty when there was none. */
  did: string[]
  /** From the rise to the end, in ms. */
  ms: number
  /** Frames in which it still went on, 2.5 s after the rise began. */
  late: number
  /** Frames in which it still went on after the first key or press, or null without one. */
  afterPress: number | null
}

/** From now on the page writes down what the opening does. A page that loads forgets it. */
const film = (page: Page) =>
  page.evaluate(() => {
    const shot = { did: [] as string[], ms: 0, late: 0, afterPress: null as number | null }
    let start = Infinity
    const now = () => document.querySelector<HTMLElement>('[data-opening]')?.dataset.opening
    const look = () => {
      const state = now()
      const last = shot.did.at(-1)
      if (state ? state === last : !last || last === 'over') return
      if (state === 'rises') start = performance.now()
      if (!state) shot.ms = performance.now() - start
      shot.did.push(state ?? 'over')
    }
    new MutationObserver(look).observe(document.body, {
      subtree: true,
      childList: true,
      attributeFilter: ['data-opening'],
    })
    look()
    const press = () => {
      if (now()) shot.afterPress ??= 0
    }
    for (const kind of ['keydown', 'pointerdown']) window.addEventListener(kind, press, true)
    const count = (time: number) => {
      if (now()) {
        if (time - start > 2500) shot.late++
        if (shot.afterPress !== null) shot.afterPress++
      }
      requestAnimationFrame(count)
    }
    requestAnimationFrame(count)
    Object.assign(window, { shot })
  })
const filmed = (page: Page) => page.evaluate(() => (window as unknown as { shot: Shot }).shot)

type Moment = keyof typeof t.dev.table3d.moments

/** From the list of the moments to one of them, so that nothing of it is missed. */
async function choose(page: Page, moment: Moment) {
  const link = page.getByRole('link', { name: t.dev.table3d.moments[moment], exact: true })
  await expect(link).toBeVisible()
  await film(page)
  await link.click()
}
async function open(page: Page, moment: Moment) {
  await page.goto('/dev/mesa3d')
  await choose(page, moment)
}

/**
 * Leaves the table and reloads. Not a reload of the table itself: these browsers may not have drawn
 * one good picture yet, and the next page would then begin flat, because it takes that for a table
 * that froze (features/board3d/level.ts).
 */
async function leaveAndReload(page: Page) {
  await page.goBack()
  await expect(board(page)).toHaveCount(0)
  await page.reload()
}

/**
 * Where the corners, numbers and harbours of the island are. The table says it once nothing moves, and
 * before it draws: so whether a game opens with the shot is clear long before the first picture.
 */
async function parts(page: Page) {
  const table = page.locator('[data-parts]')
  await expect(table).toBeAttached({ timeout: 25_000 })
  return table.getAttribute('data-parts')
}

/** The table stands in the view of the game, and nothing moved to it. */
async function expectNone(page: Page) {
  await parts(page)
  await expect(opening(page)).toHaveCount(0)
  expect((await filmed(page)).did).toEqual([])
}

/** What ended the shot is the key or the press, and at once. */
async function expectEnded(page: Page) {
  await expect(opening(page)).toHaveCount(0)
  const { did, afterPress } = await filmed(page)
  expect(did.at(-1)).toBe('over')
  // Not null: it came while the shot was on.
  expect(afterPress).not.toBeNull()
  expect(afterPress).toBeLessThanOrEqual(2)
}

test('it shows the hall, rises to the view of the game, and does not come back', async ({
  page,
}) => {
  // The one test that sees all of it: the processor takes long to have the hall ready.
  test.setTimeout(75_000)
  // Somebody else has to act: for who must, the flat board stands in while a table is slow to come.
  await open(page, 'espera')
  await expect(opening(page)).toHaveAttribute('data-opening', 'rises', { timeout: 50_000 })
  await expect(opening(page)).toHaveCount(0, { timeout: 15_000 })
  const { did, ms, late } = await filmed(page)
  expect(did).toEqual(['sits', 'rises', 'over'])
  // Half a second to look and two to rise. The first frame after that ends it.
  expect(ms).toBeGreaterThan(2400)
  expect(late).toBeLessThanOrEqual(2)
  const seen = await parts(page)
  expect(JSON.parse(seen ?? '[]')).toHaveLength(54 + 19 + 9)

  // The same game again: at once the same view, to the pixel.
  await leaveAndReload(page)
  await choose(page, 'espera')
  await expectNone(page)
  expect(await parts(page)).toBe(seen)
})

test('any key ends it at once', async ({ page }) => {
  await open(page, 'espera')
  await expect(opening(page)).toBeAttached({ timeout: 25_000 })
  await page.keyboard.press('Shift')
  await expectEnded(page)
})

test('the panels work all the time: the first press on a button counts', async ({ page }) => {
  await open(page, 'espera')
  await expect(opening(page)).toBeAttached({ timeout: 25_000 })
  await page.getByRole('button', { name: t.game.screen.tableTalk, exact: true }).click()
  await expect(page.getByRole('dialog', { name: t.game.screen.tableTalk })).toBeVisible()
  await expectEnded(page)
})

test('a tap on the board ends it and chooses no place', async ({ page }) => {
  await page.goto('/dev/tablero3d?position=empty&offer=corners&level=low&opening=true')
  await film(page)
  const places = gamePage(page).places
  await expect(places).toHaveCount(54, { timeout: 25_000 })
  await expect(opening(page)).toBeAttached()
  const box = (await board(page).boundingBox())!
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2)
  await expectEnded(page)
  await expect(page.locator('[data-target][aria-pressed=true]')).toHaveCount(0)
  // From then on the board answers as always.
  await places.first().press('Enter')
  await expect(page.locator('[data-target][aria-pressed=true]')).toHaveCount(1)
})

test('who has to act plays at once, also where the table is slow to come', async ({ page }) => {
  await open(page, 'empieza')
  await expect(opening(page)).toBeAttached({ timeout: 25_000 })
  await page.getByRole('button', { name: t.status.turn.roll, exact: true }).click()
  await expect(page.getByTestId('sent')).toHaveText('[{"type":"roll_first"}]')
  await expect(opening(page)).toHaveCount(0)
  expect((await filmed(page)).did.at(-1)).toBe('over')
})

test('who only watches gets it at the first look, also in the middle of a game', async ({
  page,
}) => {
  await open(page, 'mirar')
  await expect(opening(page)).toBeAttached({ timeout: 25_000 })
  await page.keyboard.press('Shift')
  await expectEnded(page)
  await leaveAndReload(page)
  await choose(page, 'mirar')
  await expectNone(page)
})

for (const [why, moment] of [
  ['a player comes back to a running game', 'turno'],
  ['it is their move and little time is left', 'apurado'],
] as const) {
  test(`there is none when ${why}`, async ({ page }) => {
    await open(page, moment)
    await expectNone(page)
  })
}

test('there is none with reduced motion', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await open(page, 'espera')
  await expectNone(page)
})

test('there is none where the processor draws', async ({ page }) => {
  await page.goto('/dev/mesa3d')
  // As a player has it: the other specs ask for patience.
  await page.evaluate(key => localStorage.removeItem(key), BOARD_VIEW_PATIENT_KEY)
  await open(page, 'espera')
  await expectNone(page)
})

test('a real game opens with it once, and not after a reload or for who comes back', async ({
  api,
  loginAs,
}) => {
  const users = [await registerUser(api), await registerUser(api), await registerUser(api)]
  const game = await startGame(api, users)
  const page = await loginAs(users[0])
  await page.setViewportSize({ width: 480, height: 480 })
  // Within the app, as from a room, so that the page can write down all of it.
  const enter = async () => {
    await film(page)
    await page.evaluate(address => {
      history.pushState(null, '', address)
      dispatchEvent(new PopStateEvent('popstate'))
    }, `/partida/${game}`)
  }
  await page.goto('/home')
  await enter()
  await expect(opening(page)).toBeAttached({ timeout: 25_000 })
  // Everybody rolls for who starts, so the flat board may stand in here and end it too.
  await page.keyboard.press('Shift')
  await expect(opening(page)).toHaveCount(0)

  await leaveAndReload(page)
  await enter()
  await expectNone(page)
})
