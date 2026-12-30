/**
 * A page whose own files do not arrive, on a site of its own: the scripts really go away from its
 * disk, its server really stops, and an update really gives every script another name.
 */
import { t } from '../src/i18n/es'
import { AUTH_TOKEN_KEY } from '../src/lib/auth'
import { BOARD_VIEW_KEY } from '../src/types/board-view'
import {
  type APIRequestContext,
  expect,
  gamePage,
  registerUser,
  startGame,
  test,
  type Page,
} from './fixtures'
import { startSiteToBreak } from './support/site'

const { offline, broken } = t.errors.lostPage
/** A site of its own for one group, which breaks it one test after the other. */
function siteToBreak() {
  const its = {} as Awaited<ReturnType<typeof startSiteToBreak>>
  test.describe.configure({ mode: 'default' })
  test.beforeAll(async () => {
    test.setTimeout(90_000)
    Object.assign(its, await startSiteToBreak())
  })
  test.afterEach(() => its.giveBack())
  test.afterAll(() => its.stop?.())
  return its
}

type Playwright = {
  request: { newContext: (options: { baseURL: string }) => Promise<APIRequestContext> }
}

/** The form is open only when the page has started. */
const form = (page: Page) => page.getByLabel(t.auth.fields.email)
const title = (page: Page, name: string) => page.getByRole('heading', { name })
const retry = (page: Page) => page.getByRole('button', { name: t.common.retry })

/** How often the browser asked for a page so far. */
function countLoads(page: Page) {
  let loads = 0
  page.on('request', request => {
    if (request.isNavigationRequest()) loads++
  })
  return () => loads
}

/** The landing page, ready for a tap on the way to the login, whose files are not here yet. */
async function openLanding(page: Page, url: string) {
  await page.goto(url)
  await expect(page.locator('#lost-page')).toHaveCount(0) // React has started.
  return page.getByRole('navigation').getByRole('link', { name: t.auth.signIn })
}

test.describe('the first load', () => {
  const site = siteToBreak()

  for (const [what, files] of [
    ['the first script', /^index-/],
    ['a part of the page', /^login-/],
  ] as const) {
    test(`${what} is lost for a moment: the page comes by itself`, async ({ page }) => {
      site.lose(files)
      const again = page.waitForRequest(request => request.isNavigationRequest() && loads() > 1)
      const loads = countLoads(page)
      await page.goto(`${site.url}/login`)
      await again
      site.giveBack()
      await expect(form(page)).toBeEnabled({ timeout: 15_000 })
    })

    test(`${what} stays away: a few reloads, then one tap when it is back`, async ({ page }) => {
      site.lose(files)
      const loads = countLoads(page)
      await page.goto(`${site.url}/login`)
      await expect(title(page, broken.title)).toBeVisible({ timeout: 25_000 })
      await expect(page.getByRole('heading', { name: t.errors.crash.title })).toHaveCount(0)
      expect(loads()).toBe(4)

      // A tap is one more try and not a new round.
      await retry(page).click()
      await expect.poll(loads).toBe(5)
      await expect(title(page, broken.title)).toBeVisible({ timeout: 15_000 })
      expect(loads()).toBe(5)

      site.giveBack()
      await retry(page).click()
      await expect(form(page)).toBeEnabled({ timeout: 15_000 })
    })
  }
})

test.describe('from page to page', () => {
  const site = siteToBreak()

  test('without a connection: it says so, and goes on when it is back', async ({ page }) => {
    const link = await openLanding(page, site.url)
    const loads = countLoads(page)
    await page.context().setOffline(true)
    await link.click()
    await expect(title(page, offline.title)).toBeVisible()
    await expect(page.getByText(offline.description)).toBeVisible()
    await retry(page).click()
    await expect(retry(page)).toBeEnabled()
    await expect(title(page, offline.title)).toBeVisible()
    expect(loads()).toBe(0)

    await page.context().setOffline(false)
    await expect(form(page)).toBeEnabled({ timeout: 15_000 })
    expect(new URL(page.url()).pathname).toBe('/login')
  })

  test('the server is away while it restarts: the page waits for it', async ({ page }) => {
    const link = await openLanding(page, site.url)
    await site.stopPages()
    try {
      await link.click()
      await expect(title(page, offline.title)).toBeVisible()
    } finally {
      await site.startPages()
    }
    await expect(form(page)).toBeEnabled({ timeout: 15_000 })
  })

  test('a tab from before an update opens the next page without a tap', async ({ page }) => {
    const link = await openLanding(page, site.url)
    const loads = countLoads(page)
    await site.update()
    await link.click()
    await expect(form(page)).toBeEnabled({ timeout: 15_000 })
    expect(loads()).toBe(1)
  })

  /** A game with three people on this site, on a page with the session of the first. */
  async function sitDown(page: Page, playwright: Playwright) {
    const api = await playwright.request.newContext({ baseURL: site.backendUrl })
    const users = [await registerUser(api), await registerUser(api), await registerUser(api)]
    const game = `${site.url}/partida/${await startGame(api, users)}`
    await api.dispose()
    // Not a page of the app: it would bring files that have to be missing later.
    await page.goto(`${site.url}/manifest.webmanifest`)
    await page.evaluate(values => values.forEach(value => localStorage.setItem(...value)), [
      [AUTH_TOKEN_KEY, users[0].token],
      [BOARD_VIEW_KEY, 'flat'],
    ] as [string, string][])
    return game
  }

  /** The seat is still this player's, and the server takes the move. */
  async function playOn(page: Page) {
    const { roll } = gamePage(page)
    await expect(roll).toBeVisible({ timeout: 15_000 })
    await roll.click()
    await expect(roll).toBeHidden()
  }

  test('the page of a running game is lost for a moment, and the game goes on', async ({
    page,
    playwright,
  }) => {
    const game = await sitDown(page, playwright)
    const loads = countLoads(page)
    site.lose(/^GameScreen-/)
    await page.goto(game)
    await expect.poll(loads).toBeGreaterThan(1)
    site.giveBack()
    await playOn(page)
  })

  test('who leaves a running game without a connection finds the seat again', async ({
    page,
    playwright,
  }) => {
    const game = await sitDown(page, playwright)
    await page.goto(game)
    await expect(gamePage(page).roll).toBeVisible({ timeout: 15_000 })
    await page.context().setOffline(true)
    await page.getByRole('link', { name: t.game.screen.leaveKeepingSeat }).click()
    await expect(title(page, offline.title)).toBeVisible()
    await page.context().setOffline(false)
    await expect(page.getByRole('button', { name: t.room.start.create.action })).toBeEnabled({
      timeout: 15_000,
    })
    await page.goto(game)
    await playOn(page)
  })
})
