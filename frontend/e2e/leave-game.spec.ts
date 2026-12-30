/** Leaving a private game for good: a bot plays on, and who left can still report the others. */
import { t } from '../src/i18n/es'
import type { GamesResponse } from '../src/types/game'
import {
  test,
  expect,
  authHeaders,
  createGuest,
  gamePage,
  registerUser,
  startGame,
  userId,
  type APIRequestContext,
  type Locator,
  type Page,
  type TestUser,
} from './fixtures'

const text = t.matchmaking.leaveGame
const moderation = t.moderation
const button = (scope: Page | Locator, name: string) =>
  scope.getByRole('button', { name, exact: true })
const question = (page: Page) => page.getByRole('alertdialog', { name: text.title })

async function running(api: APIRequestContext, user: TestUser) {
  const response = await api.get('/games?status__in=running', { headers: authHeaders(user) })
  expect(response.ok(), await response.text()).toBe(true)
  return ((await response.json()) as GamesResponse).items
}

test('a bot plays on for who leaves, and they can still report somebody', async ({
  api,
  loginAs,
}, info) => {
  test.setTimeout(60_000) // three people, a bot and four widths: 23 s on a quiet machine
  const people = [await registerUser(api), await createGuest(api), await createGuest(api)]
  const [ana, beto, eva] = people
  const gameId = await startGame(api, people)
  const [page, other, third] = await Promise.all([ana, beto, eva].map(loginAs))
  await Promise.all(
    [page, other, third].map(async one => {
      await one.setViewportSize({ width: 1440, height: 900 })
      await one.goto(`/partida/${gameId}`)
    })
  )
  // All roll for the first turn. Then the others wait for Ana, and nothing goes on without her.
  await expect(gamePage(page).roll).toBeEnabled()
  for (const one of [other, third]) {
    await gamePage(one).roll.click()
    await expect(gamePage(one).roll).toBeHidden()
  }
  const [before] = await running(api, beto)
  expect(before.awaited_seats).toEqual([0])

  // The arrow keeps the place. To give it up is another button, which asks first.
  await expect(page.getByRole('link', { name: t.game.screen.leaveKeepingSeat })).toBeVisible()
  await button(page, text.action).click()
  await expect(question(page)).toContainText(text.privateText)
  await expect(button(page, text.cancel)).toBeFocused()
  await page.screenshot({ path: info.outputPath('question-1440.png') })
  await button(page, text.cancel).click()
  await expect(question(page)).toBeHidden()
  await expect(gamePage(page).roll).toBeEnabled()

  await button(page, text.action).click()
  await button(page, text.confirm).click()
  await expect(page).toHaveURL('/home')
  await expect(page.getByText(text.left)).toBeVisible()
  await expect(page.getByText(t.home.games.empty.title)).toBeVisible()
  expect(await running(api, ana)).toEqual([])

  // The bot rolls for her, so the game goes on.
  await expect
    .poll(async () => (await running(api, beto))[0].seq, { timeout: 20_000 })
    .toBeGreaterThan(before.seq)
  await other.locator('[data-plate="0"]').getByRole('button').click()
  await expect(other.getByText(t.status.details.bot.left)).toBeVisible()
  await other.keyboard.press('Escape')
  const [game] = await running(api, beto)
  expect(game.seats.map(({ left }) => left)).toEqual([true, false, false])

  // A reload keeps the people of that game at hand.
  await page.reload()
  for (const [width, height] of [
    [1440, 900],
    [360, 740],
  ]) {
    await page.setViewportSize({ width, height })
    await expect(page.getByRole('heading', { name: moderation.justLeft.title })).toBeVisible()
    await page.screenshot({ path: info.outputPath(`home-${width}.png`) })
  }
  await button(page, moderation.options(beto.name)).click()
  await button(page, moderation.report.action).click()
  await page.getByLabel(moderation.report.reason).selectOption('offensive_name')
  await page.screenshot({ path: info.outputPath('report-360.png') })
  await button(page, moderation.report.send).click()
  await expect(page.getByText(moderation.report.sent)).toBeVisible()
  const data = { game_id: gameId, user_id: await userId(api, beto), reason: 'other', text: null }
  const again = await api.post('/reports', { headers: authHeaders(ana), data })
  expect(await again.json()).toMatchObject({ error_code: 'already_reported' })

  // There is no way back, and to leave again changes nothing.
  const left = await api.post(`/games/${gameId}/leave`, { headers: authHeaders(ana), data: {} })
  expect(await left.json()).toMatchObject({ ranked: false, counts_as_loss: false })
  await page.goto(`/partida/${gameId}`)
  await expect(page.getByText(t.connection.gameNotFound.title)).toBeVisible()
})

test('on a phone it is in the sheet, and the last person reads that the game stops', async ({
  api,
  loginAs,
}, info) => {
  const people = [await createGuest(api), await createGuest(api), await createGuest(api)]
  const [ana, ...others] = people
  const gameId = await startGame(api, people)
  for (const other of others) {
    const gone = await api.post(`/games/${gameId}/leave`, { headers: authHeaders(other), data: {} })
    expect(gone.ok(), await gone.text()).toBe(true)
  }
  const page = await loginAs(ana)
  await page.setViewportSize({ width: 360, height: 740 })
  await page.goto(`/partida/${gameId}`)
  await button(page, t.game.screen.tableTalk).click()
  await page.screenshot({ path: info.outputPath('sheet-360.png') })
  await button(page, text.action).click()
  await expect(question(page)).toContainText(text.privateAloneText)
  await expect(button(page, text.confirm)).toBeInViewport({ ratio: 1 })
  await page.screenshot({ path: info.outputPath('question-360.png') })
  await button(page, text.confirm).click()
  await expect(page).toHaveURL('/home')
  expect(await running(api, ana)).toEqual([])
})
