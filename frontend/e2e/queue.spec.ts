/** The search for a ranked game, on the real server. */
import {
  test,
  expect,
  authHeaders,
  continueWithGoogle,
  createGuest,
  createRoom,
  errorToast,
  gamePage,
  registerUser,
  startGame,
  uniqueEmail,
  type APIRequestContext,
  type Page,
  type TestUser,
} from './fixtures'
import { t } from '../src/i18n/es'

const text = t.matchmaking

// There is one queue for everybody, so two of these at once would play with each other. For the same
// reason each test ends with nobody in it.
test.describe.configure({ mode: 'default' })

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const heading = (page: Page, name: string) => page.getByRole('heading', { name, exact: true })

async function search(page: Page) {
  await page.goto('/clasificatoria')
  await button(page, text.search).click()
  await expect(heading(page, text.waiting.title)).toBeVisible()
}

/** Leaves the queue as another device would. */
async function leaveQueue(api: APIRequestContext, user: TestUser) {
  const response = await api.delete('/queue', { headers: authHeaders(user) })
  expect(response.status()).toBe(204)
}

test('four people are matched and reach the first roll, and leaving warns first', async ({
  api,
  loginAs,
}) => {
  test.setTimeout(120_000)
  const users = await Promise.all([1, 2, 3, 4].map(() => registerUser(api)))
  const pages = await Promise.all(users.map(loginAs))
  const [first, ...others] = pages

  // One of them comes from the home page, and reads what is at stake.
  await first.goto('/home')
  await first.getByRole('link', { name: text.start.action }).click()
  await expect(first).toHaveURL('/clasificatoria')
  for (const rule of [text.rules.rating, text.rules.table, text.rules.leaving]) {
    await expect(first.getByText(rule.title)).toBeVisible()
  }
  await button(first, text.search).click()
  await expect(first.getByText(text.waiting.near)).toBeVisible()
  // It counts. A busy machine may not look in the very second of 0:02.
  await expect(first.getByRole('timer')).toHaveText(/^0:(0[2-9]|1\d)$/)

  await Promise.all(
    others.map(async page => {
      await page.goto('/clasificatoria')
      await button(page, text.search).click()
    })
  )
  for (const page of pages) await expect(page).toHaveURL(/\/partida\//)
  expect(new Set(pages.map(page => page.url())).size).toBe(1)
  for (const page of pages) await expect(gamePage(page).roll).toBeEnabled()
  await gamePage(first).roll.click()
  await expect(gamePage(first).roll).toBeHidden()

  // The safe answer has the focus, and Escape is one too.
  const exit = button(first, t.game.screen.leave)
  const warning = first.getByRole('alertdialog', { name: text.leaveGame.title })
  await exit.press('Enter')
  await expect(warning).toContainText(text.leaveGame.text)
  await expect(button(first, text.leaveGame.cancel)).toBeFocused()
  await first.keyboard.press('Escape')
  await expect(warning).toBeHidden()
  await expect(first).toHaveURL(/\/partida\//)

  await exit.click()
  await button(first, text.leaveGame.confirm).click()
  await expect(first).toHaveURL('/home')
  await expect(first.getByText(text.leaveGame.lost)).toBeVisible()

  // Who left may search again, though the others still play that game.
  await first.getByRole('link', { name: text.start.action }).click()
  await button(first, text.search).click()
  await expect(heading(first, text.waiting.title)).toBeVisible()
  await button(first, text.waiting.leave).click()
  await expect(button(first, text.search)).toBeEnabled()
})

test('the search is one for all the tabs, and ends when its page is left', async ({
  authedPage: page,
}) => {
  await search(page)
  const second = await page.context().newPage()
  await second.goto('/clasificatoria')
  await expect(heading(second, text.waiting.title)).toBeVisible()

  // A reload keeps the place and the time.
  await expect(page.getByRole('timer')).not.toHaveText(/^0:0[01]$/)
  await page.reload()
  await expect(page.getByRole('timer')).not.toHaveText(/^0:0[01]$/)

  await button(page, text.waiting.leave).click()
  await expect(button(page, text.search)).toBeEnabled()
  await expect(page.getByText(text.ended.elsewhere)).toBeHidden()
  await expect(second.getByText(text.ended.elsewhere)).toBeVisible()

  await button(page, text.search).click()
  await expect(heading(second, text.waiting.title)).toBeVisible()
  await page.getByRole('navigation').getByRole('link').first().click()
  await expect(page).toHaveURL('/home')
  await expect(second.getByText(text.ended.elsewhere)).toBeVisible()
})

test('a guest makes an account and comes back to search', async ({ api, loginAs }) => {
  const page = await loginAs(await createGuest(api))
  await page.goto('/clasificatoria')
  await expect(heading(page, text.guest.title)).toBeVisible()
  await expect(button(page, text.search)).toBeHidden()
  await page.getByRole('link', { name: text.guest.action }).click()
  await continueWithGoogle(page, uniqueEmail())
  await expect(page).toHaveURL('/clasificatoria')
  await expect(button(page, text.search)).toBeEnabled()
})

test('a room is left for the search, and a game is not', async ({ api, loginAs }) => {
  const users = [await registerUser(api), await registerUser(api), await registerUser(api)]
  const [ana] = users
  const page = await loginAs(ana)
  await createRoom(api, ana)
  await page.goto('/clasificatoria')
  await expect(page.getByText(text.room.text)).toBeVisible()
  await button(page, text.search).click()
  await expect(heading(page, text.waiting.title)).toBeVisible()
  await button(page, text.waiting.leave).click()
  await expect(button(page, text.search)).toBeEnabled()
  await expect(page.getByText(text.room.text)).toBeHidden()

  // The game begins while this page is open, and only the server knows.
  const gameId = await startGame(api, users)
  await button(page, text.search).click()
  await expect(heading(page, text.playing.title)).toBeVisible()
  await expect(errorToast(page)).toHaveCount(0)
  await page.reload()
  await page.getByRole('link', { name: text.playing.action }).click()
  await expect(page).toHaveURL(`/partida/${gameId}`)
})

test('a lost connection: the place is kept, or lost, or a game was found', async ({
  api,
  loginAs,
}) => {
  const users = [await registerUser(api), await registerUser(api), await registerUser(api)]
  // Three connections at once, because each takes some seconds to be noticed.
  const [kept, lost, found] = await Promise.all(users.map(loginAs))
  const pages = [kept, lost, found]
  // Three would be a table after 30 s: this ends long before.
  await Promise.all(pages.map(search))
  await Promise.all(pages.map(page => page.context().setOffline(true)))
  for (const page of pages) {
    await expect(page.getByText(text.waiting.keepsPlace)).toBeVisible({ timeout: 15_000 })
  }

  // What the server does after a minute, and what it did if the line dropped a moment too late.
  await leaveQueue(api, users[1])
  await leaveQueue(api, users[2])
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const gameId = await startGame(api, [users[2], ana, luis])
  await Promise.all(pages.map(page => page.context().setOffline(false)))

  await expect(kept.getByText(text.waiting.near)).toBeVisible()
  await expect(lost.getByText(text.ended.lost)).toBeVisible()
  await expect(button(lost, text.search)).toBeEnabled()
  await expect(found).toHaveURL(`/partida/${gameId}`)
  await button(kept, text.waiting.leave).click()
  await expect(button(kept, text.search)).toBeEnabled()
})
