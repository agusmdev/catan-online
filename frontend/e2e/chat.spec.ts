/** People who write to each other during a game, on the real server. */
import {
  test,
  expect,
  authHeaders,
  createGuest,
  createRoom,
  errorToast,
  gamePage,
  joinRoom,
  playStep,
  registerUser,
  startGame,
  storeFinishedGame,
  type APIRequestContext,
  type Page,
  type TestUser,
} from './fixtures'
import { t } from '../src/i18n/es'
import type { ChatMessage } from '../src/types/chat'
import type { Page as List } from '../src/types/ranking'

const text = t.chat
const PHONE = { width: 360, height: 740 }

/** The button, by how many messages are new. */
const button = (page: Page, unread = 0) =>
  page.getByRole('button', { name: text.open(unread), exact: true })
/** The chat: beside the board, or in a sheet over it. */
const chat = (page: Page) =>
  page
    .getByRole('region', { name: text.title, exact: true })
    .or(page.getByRole('dialog', { name: text.title }))
const field = (page: Page) => chat(page).getByRole('textbox', { name: text.write })
const lines = (page: Page) =>
  chat(page).getByRole('region', { name: text.messages }).getByRole('listitem')

async function say(page: Page, words: string) {
  await field(page).fill(words)
  await field(page).press('Enter')
  await expect(field(page)).toHaveValue('')
}

/** Somebody writes from elsewhere. */
async function write(api: APIRequestContext, user: TestUser, gameId: string, words: string) {
  const data = { text: words }
  const answer = await api.post(`/games/${gameId}/chat`, { headers: authHeaders(user), data })
  expect(answer.status(), await answer.text()).toBe(201)
}

async function stored(api: APIRequestContext, user: TestUser, gameId: string) {
  const answer = await api.get(`/games/${gameId}/chat`, { headers: authHeaders(user) })
  return ((await answer.json()) as List<ChatMessage>).items.map(message => message.text)
}

/** Ana, Beto and Caro at a table, and the pages of the first two. */
async function sitDown(api: APIRequestContext, loginAs: (user: TestUser) => Promise<Page>) {
  const users = [
    await registerUser(api),
    await createGuest(api, 'Beto Prueba'),
    await createGuest(api, 'Caro Prueba'),
  ]
  const gameId = await startGame(api, users)
  const pages = await Promise.all(users.slice(0, 2).map(loginAs))
  await Promise.all(pages.map(page => page.goto(`/partida/${gameId}`)))
  for (const page of pages) await expect(gamePage(page).board).toBeVisible()
  return { gameId, users, pages }
}

test.describe.configure({ timeout: 90_000 })

test('two people talk while they play', async ({ api, loginAs }) => {
  const {
    gameId,
    users: [ana],
    pages: [one, two],
  } = await sitDown(api, loginAs)

  await button(one).click()
  await expect(chat(one).getByText(text.empty)).toBeVisible()
  await expect(field(one)).toBeFocused()
  await say(one, '  Hola   a todos  ')
  await expect(lines(one)).toHaveText([`${text.you}Hola a todos`])
  await expect(field(one)).toBeFocused()

  // The other one hears of it, and has read it once the chat is open.
  await expect(button(two, 1)).toBeVisible()
  await expect(two.getByTestId('aloud')).toContainText(text.said(ana.name, 'Hola a todos'))
  await button(two, 1).click()
  await expect(lines(two)).toHaveText([`${ana.name}Hola a todos`])
  await expect(button(two)).toBeVisible()

  // What a player writes is text, whatever it looks like.
  const code = '<b>oveja</b> https://example.com'
  await say(two, code)
  await expect(lines(one).last()).toContainText(code)
  await expect(chat(one).locator('b, a')).toHaveCount(0)
  await expect(button(one)).toBeVisible() // It is open: nothing is new.

  // A move takes neither the draft nor the focus, and the keys of the draft play nothing.
  await field(two).fill('')
  await field(two).pressSequentially('Me falta ')
  await expect(async () => expect(await playStep(one)).toBe('roll')).toPass()
  await expect(gamePage(two).roll).toBeEnabled()
  await two.keyboard.type('trigo')
  await expect(field(two)).toBeFocused()
  await expect(field(two)).toHaveValue('Me falta trigo')

  // Escape gives the focus back, and the draft waits.
  await two.keyboard.press('Escape')
  await expect(chat(two)).toBeHidden()
  await expect(button(two)).toBeFocused()
  await two.keyboard.press('Enter')
  await expect(field(two)).toHaveValue('Me falta trigo')

  // A reload keeps the history, and nothing in it is new.
  await one.reload()
  await expect(gamePage(one).board).toBeVisible()
  await button(one).click()
  await expect(lines(one)).toHaveCount(2)
  await expect(lines(one).last()).toContainText(code)
  expect(await stored(api, ana, gameId)).toEqual([code, 'Hola a todos'])
})

test('on a phone the chat leaves the island and the field in view', async ({ api, loginAs }) => {
  const {
    gameId,
    users: [, , caro],
    pages: [page],
  } = await sitDown(api, loginAs)
  await page.setViewportSize(PHONE)
  for (let line = 1; line <= 5; line++) await write(api, caro, gameId, `Mensaje ${line}`)

  await button(page, 5).click()
  await say(page, 'Una frase larga que necesita más de una línea en un teléfono angosto')

  await expect(lines(page)).toHaveCount(6)
  await expect(lines(page).last()).toBeInViewport({ ratio: 1 })
  const sheet = await chat(page).evaluate(element => element.getBoundingClientRect().toJSON())
  expect(sheet.top).toBeGreaterThan(PHONE.height * 0.3)
  expect([sheet.left, sheet.right]).toEqual([0, PHONE.width])
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(PHONE.width)

  // The keyboard of some phones makes the window lower. The chat keeps its draft and its end.
  await field(page).fill('Sigo escribiendo')
  await page.setViewportSize({ width: 360, height: 400 })
  await expect(field(page)).toBeInViewport({ ratio: 1 })
  await expect(field(page)).toBeFocused()
  await expect(field(page)).toHaveValue('Sigo escribiendo')
  await expect(lines(page).last()).toBeInViewport({ ratio: 1 })
  // Another layout, and the same chat.
  await page.setViewportSize({ width: 1440, height: 900 })
  await expect(field(page)).toHaveValue('Sigo escribiendo')
})

test('what was not sent stays in the field', async ({ api, loginAs }) => {
  const {
    gameId,
    users: [ana, , caro],
    pages: [page],
  } = await sitDown(api, loginAs)
  await button(page).click()
  await page.context().setOffline(true)

  await field(page).fill('¿Me oyen?')
  await chat(page).getByRole('button', { name: text.send }).click()

  await expect(errorToast(page)).toContainText(text.sendFailed)
  await expect(field(page)).toHaveValue('¿Me oyen?')
  // What the others write meanwhile is there when the connection is back.
  await expect(gamePage(page).lost).toBeVisible({ timeout: 25_000 })
  await write(api, caro, gameId, 'Se fue la luz')
  await page.context().setOffline(false)
  await expect(lines(page)).toHaveText(['Caro PruebaSe fue la luz'], { timeout: 20_000 })
  await field(page).press('Enter')
  await expect(field(page)).toHaveValue('')

  // Nobody writes too fast.
  for (const words of ['Uno', 'Dos', 'Tres', 'Cuatro']) await write(api, ana, gameId, words)
  await field(page).fill('Cinco')
  await field(page).press('Enter')
  await expect(errorToast(page).last()).toContainText(t.errors.byCode.chat_limit_reached)
  await expect(field(page)).toHaveValue('Cinco')
})

test('the words of a person go away when one blocks them', async ({ api, loginAs }) => {
  const {
    gameId,
    users: [, beto, caro],
    pages: [page],
  } = await sitDown(api, loginAs)
  await write(api, beto, gameId, 'Molesto')
  await write(api, caro, gameId, 'Buenas')
  await button(page, 2).click()
  await expect(lines(page)).toHaveCount(2)

  await page.locator('[data-plate="1"]').getByRole('button').click()
  await page.getByRole('button', { name: t.moderation.block.action, exact: true }).click()
  const question = page.getByRole('alertdialog')
  await question.getByRole('button', { name: t.moderation.block.action, exact: true }).click()

  await expect(question).toBeHidden()
  await expect(page.locator('ol > li', { hasText: 'Molesto' })).toHaveCount(0)
  await write(api, beto, gameId, 'Sigo molestando')
  await write(api, caro, gameId, 'Qué paz')
  await expect(page.locator('ol > li', { hasText: 'Qué paz' })).toHaveCount(1)
  await expect(page.locator('ol > li', { hasText: 'molestando' })).toHaveCount(0)
})

test('after a lost connection the chat is what the server has', async ({ api, loginAs }) => {
  const {
    gameId,
    users: [ana, beto, caro],
    pages: [page],
  } = await sitDown(api, loginAs)
  await write(api, beto, gameId, 'Molesto')
  await write(api, caro, gameId, 'Buenas')
  await button(page, 2).click()
  await expect(lines(page)).toHaveCount(2)

  await page.context().setOffline(true)
  // Ana blocks Beto on another device, and Caro goes on.
  const me = await api.get('/users/me', { headers: authHeaders(beto) })
  const { id } = (await me.json()) as { id: string }
  const blocked = await api.put(`/blocks/${id}`, { headers: authHeaders(ana) })
  expect(blocked.status(), await blocked.text()).toBe(200)
  await write(api, caro, gameId, '¿Sigues ahí?')
  await expect(gamePage(page).lost).toBeVisible({ timeout: 40_000 })
  await page.context().setOffline(false)

  await expect(lines(page).last()).toContainText('¿Sigues ahí?', { timeout: 40_000 })
  await expect(lines(page).filter({ hasText: 'Molesto' })).toHaveCount(0)
  await expect(lines(page)).toHaveCount(2)
})

test('the chat of the waiting room goes on in the game', async ({ api, loginAs }) => {
  const [ana, beto, caro] = [
    await registerUser(api),
    await createGuest(api, 'Beto Prueba'),
    await createGuest(api, 'Caro Prueba'),
  ]
  const room = await createRoom(api, ana, { players: 3 })
  await joinRoom(api, beto, room.code)
  await joinRoom(api, caro, room.code)
  const [host, guest] = [await loginAs(ana), await loginAs(beto)]
  await guest.setViewportSize(PHONE)
  for (const page of [host, guest]) await page.goto(`/sala/${room.room_id}`)

  await expect(chat(host).getByText(text.emptyRoom)).toBeVisible()
  await say(host, '¿Jugamos?')
  await expect(lines(guest)).toHaveText([`${ana.name}¿Jugamos?`])
  await say(guest, 'Dale')
  await write(api, caro, room.room_id, 'Yo no puedo')
  await expect(lines(host)).toHaveText([
    `${text.you}¿Jugamos?`,
    'Beto PruebaDale',
    'Caro PruebaYo no puedo',
  ])

  // Caro leaves and somebody else gets the place: the words stay with who wrote them.
  const left = await api.post(`/rooms/${room.room_id}/leave`, { headers: authHeaders(caro) })
  expect(left.ok(), await left.text()).toBe(true)
  const dani = await createGuest(api, 'Dani Prueba')
  await joinRoom(api, dani, room.code)
  await expect(host.getByText('Dani Prueba').first()).toBeVisible()
  await expect(lines(host).last()).toHaveText('Caro PruebaYo no puedo')

  // On a phone the bar with the start does not lie over the field.
  await guest.evaluate(() => {
    ;(document.activeElement as HTMLElement).blur()
    window.scrollTo(0, 0)
  })
  await field(guest).focus()
  await expect
    .poll(() =>
      field(guest).evaluate(input => {
        const { left, width, top, height } = input.getBoundingClientRect()
        return document.elementFromPoint(left + width / 2, top + height - 2) === input
      })
    )
    .toBe(true)
  // What is being written survives a change in the room.
  await field(guest).fill('Falta')
  for (const user of [beto, dani]) {
    const url = `/rooms/${room.room_id}/ready`
    const answer = await api.put(url, { headers: authHeaders(user), data: { ready: true } })
    expect(answer.ok(), await answer.text()).toBe(true)
  }
  await expect(host.getByRole('button', { name: t.room.begin.action })).toBeEnabled()
  await expect(field(guest)).toHaveValue('Falta')
  await field(guest).fill('')
  await host.getByRole('button', { name: t.room.begin.action }).click()

  await expect(gamePage(host).board).toBeVisible({ timeout: 30_000 })
  await button(host).click() // Nothing is new: it was read in the room.
  await expect(lines(host)).toHaveCount(3)
  await say(host, 'Suerte')
  await expect(button(guest, 1)).toBeVisible()
})

test('who comes back to the waiting room reads what they missed', async ({ api, loginAs }) => {
  const [ana, beto] = [await registerUser(api), await createGuest(api, 'Beto Prueba')]
  const room = await createRoom(api, ana)
  await joinRoom(api, beto, room.code)
  // With a second tab nobody sees Ana go or come, so the room says nothing new.
  const [page, other] = [await loginAs(ana), await loginAs(ana)]
  for (const tab of [page, other]) {
    await tab.goto(`/sala/${room.room_id}`)
    await expect(chat(tab).getByText(text.emptyRoom)).toBeVisible()
  }
  await page.getByRole('link', { name: t.common.nav.home, exact: true }).click()
  await expect(page).toHaveURL('/home')
  await write(api, beto, room.room_id, '¿Dónde estás?')
  await expect(lines(other)).toHaveCount(1)
  await page.goBack()
  await expect(lines(page)).toHaveText(['Beto Prueba¿Dónde estás?'])
})

test('people say goodbye when the game is over', async ({ api, loginAs }) => {
  const [ana, beto] = [await createGuest(api), await createGuest(api, 'Beto Prueba')]
  const gameId = await storeFinishedGame(api, [ana, beto, null])
  const page = await loginAs(ana)
  await page.goto(`/partida/${gameId}`)
  await page.getByRole('button', { name: t.game.screen.over.board }).click()

  await button(page).click()
  await say(page, 'Buena partida')

  expect(await stored(api, beto, gameId)).toEqual(['Buena partida'])
})

test('who only watches, and the lesson, have no chat', async ({ api, loginAs, page }) => {
  await page.goto('/aprender')
  await expect(gamePage(page).board).toBeVisible()
  await expect(button(page)).toHaveCount(0)

  // Who left for good is like anyone without a seat.
  const {
    gameId,
    users: [, beto],
    pages: [, left],
  } = await sitDown(api, loginAs)
  await expect(button(left)).toBeVisible()
  await api.post(`/games/${gameId}/leave`, { headers: authHeaders(beto) })
  await expect(button(left)).toHaveCount(0)
})
