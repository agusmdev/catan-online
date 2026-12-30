/** Blocks and reports, from the places where players meet, and the links between games. */
import { t } from '../src/i18n/es'
import type { Block } from '../src/types/moderation'
import type { Page as List } from '../src/types/ranking'
import {
  test,
  expect,
  askFriend,
  authHeaders,
  befriend,
  createGuest,
  registerUser,
  startGame,
  storeFinishedGame,
  userId,
  type APIRequestContext,
  type Locator,
  type Page,
  type TestUser,
} from './fixtures'

const text = t.moderation
const button = (scope: Page | Locator, name: string) =>
  scope.getByRole('button', { name, exact: true })
const toast = (page: Page, message: string) =>
  page.locator('[data-sonner-toast]').filter({ hasText: message })
const options = (page: Page, person: TestUser) => button(page, text.options(person.name))

async function items<Item>(api: APIRequestContext, user: TestUser, path: string) {
  const response = await api.get(path, { headers: authHeaders(user) })
  expect(response.ok(), await response.text()).toBe(true)
  return ((await response.json()) as List<Item>).items
}
const blockedBy = async (api: APIRequestContext, user: TestUser) =>
  (await items<Block>(api, user, '/blocks')).map(({ player }) => player.display_name)

async function report(page: Page) {
  await button(page, text.report.action).click()
  await page.getByLabel(text.report.reason).selectOption('stalling')
  await page.getByLabel(text.report.details).fill('Tarda mucho')
  await button(page, text.report.send).click()
}

/** The server has the report: it takes only one about each person and game. */
async function expectReported(
  api: APIRequestContext,
  who: TestUser,
  whom: TestUser,
  gameId: string
) {
  const data = { game_id: gameId, user_id: await userId(api, whom), reason: 'other', text: null }
  const again = await api.post('/reports', { headers: authHeaders(who), data })
  expect(again.status()).toBe(409)
  expect(await again.json()).toMatchObject({ error_code: 'already_reported' })
}

test('block a friend, find them in the profile, and unblock them', async ({ api, loginAs }) => {
  const [ana, beto] = [await registerUser(api), await registerUser(api)]
  await befriend(api, ana, beto)
  const page = await loginAs(ana)
  await page.goto('/amigos')
  await options(page, beto).click()
  await button(page, text.block.action).click()
  const question = page.getByRole('alertdialog')
  await expect(question).toContainText(text.block.text)

  // The safe answer changes nothing.
  await button(question, text.block.cancel).click()
  await expect(question).toBeHidden()
  expect(await blockedBy(api, ana)).toEqual([])

  await button(page, text.block.action).click()
  await button(question, text.block.action).click()
  await expect(page.getByText(t.friends.list.empty.title)).toBeVisible()
  expect(await blockedBy(api, ana)).toEqual([beto.name])
  for (const user of [ana, beto]) expect(await items(api, user, '/friends')).toEqual([])

  await page.goto('/perfil')
  await button(page, text.unblock.name(beto.name)).click()
  await expect(page.getByText(text.list.empty)).toBeVisible()
  expect(await blockedBy(api, ana)).toEqual([])
})

test('block and unblock on the page of a player', async ({ api, loginAs }) => {
  const [ana, beto] = [await registerUser(api), await registerUser(api)]
  const page = await loginAs(ana)
  const id = await userId(api, beto)
  await page.goto(`/jugador/${id}`)
  await button(page, text.block.action).click()
  await button(page.getByRole('alertdialog'), text.block.action).click()
  await expect(page.getByText(text.blocked)).toBeVisible()
  expect(await blockedBy(api, ana)).toEqual([beto.name])
  // Again is the same as once.
  const headers = authHeaders(ana)
  expect((await api.put(`/blocks/${id}`, { headers, data: {} })).status()).toBe(200)
  expect(await blockedBy(api, ana)).toEqual([beto.name])

  // They can ask to be friends, and nobody tells them that it is in vain.
  await askFriend(api, beto, ana)
  await page.goto('/amigos')
  await expect(page.getByText(t.friends.list.empty.title)).toBeVisible()
  await expect(page.getByText(beto.name)).toHaveCount(0)

  // Without the block, what they asked meanwhile waits for an answer.
  await page.goto(`/jugador/${id}`)
  await button(page, text.unblock.action).click()
  await expect(button(page, text.block.action)).toBeVisible()
  expect(await blockedBy(api, ana)).toEqual([])
  await page.goto('/amigos')
  await expect(button(page, t.friends.requests.acceptName(beto.name))).toBeVisible()
  await page.goto(`/jugador/${id}`)

  // They never played together, so there is nothing to report.
  await button(page, text.report.action).click()
  await expect(page.getByText(text.report.noGame)).toBeVisible()
})

test('report after a game, once, and go from the history to the game', async ({ api, loginAs }) => {
  const [ana, beto] = [await registerUser(api), await registerUser(api)]
  const gameId = await storeFinishedGame(api, [ana, beto, null])
  const page = await loginAs(ana)
  await page.goto('/home')
  await page.getByRole('link', { name: t.ranking.standing.history }).click()
  await expect(page).toHaveURL(`/jugador/${await userId(api, ana)}`)
  await page.getByRole('link', { name: t.ranking.matches.summary.action }).click()
  await expect(page).toHaveURL(`/partida/${gameId}/resumen`)
  await options(page, beto).click()

  // It asks for the reason first.
  await button(page, text.report.action).click()
  await button(page, text.report.send).click()
  await expect(page.getByLabel(text.report.reason)).toHaveAccessibleDescription(
    text.report.chooseReason
  )
  await page.keyboard.press('Escape')

  await report(page)
  await expect(toast(page, text.report.sent)).toBeVisible()
  await expectReported(api, ana, beto, gameId)

  // Here the page finds the game that they share. A second report is no error.
  await page.goto(`/jugador/${await userId(api, beto)}`)
  await report(page)
  await expect(toast(page, text.report.alreadyText)).toBeVisible()
})

test('a guest reports in a running game, and reads why they cannot block', async ({
  api,
  loginAs,
}) => {
  const people = [await createGuest(api), await createGuest(api), await createGuest(api)]
  const [ana, beto, eva] = people
  const gameId = await startGame(api, people)
  const page = await loginAs(ana)
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto(`/partida/${gameId}`)
  await page.locator('[data-plate="1"]').getByRole('button').click()
  await expect(page.getByText(text.block.guest)).toBeVisible()
  await expect(button(page, text.block.action)).toHaveCount(0)
  await report(page)
  await expect(toast(page, text.report.sent)).toBeVisible()
  await expectReported(api, ana, beto, gameId)

  // The page of a player finds a game that goes on, too.
  await page.goto(`/jugador/${await userId(api, eva)}`)
  await report(page)
  await expect(toast(page, text.report.sent)).toBeVisible()
  await expectReported(api, ana, eva, gameId)
})
