import { t } from '../src/i18n/es'
import { AUTH_TOKEN_KEY } from '../src/lib/auth'
import type { RemovedPerson, Room, RoomPreview } from '../src/types/room'
import {
  test,
  expect,
  authHeaders,
  createRoom,
  errorToast,
  joinRoom,
  registerUser,
  createGuest,
  loginUser,
  storedToken,
  type Locator,
  type Page,
} from './fixtures'
import { holdGame } from './support/game-state'

const text = t.room
const button = (scope: Page | Locator, name: string) =>
  scope.getByRole('button', { name, exact: true })
/** The row of a place at the table, 1 to 4. */
const place = (page: Page, number: number) =>
  page.getByRole('listitem').filter({ hasText: text.seats.number(number - 1) })
const roomIdOf = (page: Page) => new URL(page.url()).pathname.split('/').at(-1)!

/** Clicks what a person sees: the label. The input itself is only for keyboards and screen readers. */
async function choose(page: Page, option: { name: string; exact?: boolean }) {
  const radio = page.getByRole('radio', option)
  await page.locator('label').filter({ has: radio }).click()
  await expect(radio).toBeChecked()
}

async function enterAsGuest(page: Page, code: string, name: string) {
  await page.goto(`/unirse/${code}`)
  await expect(page).toHaveURL(`/login?redirect=${encodeURIComponent(`/unirse/${code}`)}`)
  await page.getByLabel(t.auth.guest.name).fill(name)
  await button(page, t.auth.guest.submit).click()
  await expect(page.getByText(text.join.as(name))).toBeVisible()
  await button(page, text.join.action).click()
  await expect(page).toHaveURL(/\/sala\//)
}

test('friends enter by the link and by the code', async ({ browser, api, loginAs }) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const host = await loginAs(ana)
  await host.goto('/home')
  await button(host, text.start.create.action).click()
  await expect(host.getByRole('heading', { name: text.yourTitle })).toBeVisible()
  await host.context().grantPermissions(['clipboard-read', 'clipboard-write'])
  await button(host, text.invite.copyLink).click()
  await expect(button(host, text.invite.copied)).toBeVisible()
  const link = await host.evaluate(() => navigator.clipboard.readText())
  expect(link).toMatch(/\/unirse\/[2-9A-Z]{8}$/)
  const code = link.split('/').at(-1)!

  // By the link, without an account, on a small phone.
  const phone = await browser.newContext({ viewport: { width: 360, height: 740 } })
  const guest = await phone.newPage()
  await enterAsGuest(guest, code, 'Marta')
  // By the code, typed as somebody heard it.
  const friend = await loginAs(luis)
  await friend.goto('/home')
  await friend
    .getByLabel(text.start.join.label)
    .fill(`${code.slice(0, 4).toLowerCase()}-${code.slice(4)}`)
  await button(friend, text.start.join.action).click()
  await button(friend, text.join.action).click()
  await expect(friend).toHaveURL(`/sala/${roomIdOf(host)}`)

  // The host sees what is missing, and nobody can start yet.
  await expect(place(host, 2)).toContainText('Marta')
  await expect(place(host, 2)).toContainText(text.seats.guest)
  await expect(host.getByText(text.begin.emptySeats(1))).toBeVisible()
  await expect(button(host, text.begin.action)).toBeDisabled()
  await phone.close()
})

test('three friends settle the table and go to the first roll', async ({ api, loginAs }) => {
  const [ana, marta, luis] = [
    await registerUser(api),
    await registerUser(api),
    await registerUser(api),
  ]
  const room = await createRoom(api, ana)
  await joinRoom(api, marta, room.code)
  await joinRoom(api, luis, room.code)
  const [host, guest, friend] = [await loginAs(ana), await loginAs(marta), await loginAs(luis)]
  for (const page of [host, guest, friend]) await page.goto(`/sala/${room.room_id}`)

  // A colour that somebody has cannot be chosen, and the reason is in words.
  await choose(guest, { name: text.colour.names.red })
  await expect(
    friend.getByRole('radio', { name: text.colour.takenBy(text.colour.names.red, marta.name) })
  ).toBeDisabled()
  await expect(place(host, 2)).toContainText(text.colour.names.red)

  await button(host, text.seats.addBotAt(3)).click()
  await expect(place(friend, 4)).toContainText(text.seats.bot(text.settings.bots.levels.medium))
  await button(guest, text.ready.action).click()
  await expect(host.getByText(text.begin.notReady([luis.name]))).toBeVisible()
  await button(friend, text.ready.action).click()
  await expect(host.getByText(text.begin.readyWithBots(1))).toBeVisible()

  await button(host, text.begin.action).click()
  for (const page of [host, guest, friend]) await expect(page).toHaveURL(/\/partida\//)
})

test('a room whose game runs leads back into it', async ({ api, authedPage: page, user }) => {
  const room = await createRoom(api, user, { players: 3 })
  const headers = authHeaders(user)
  for (const seat of [1, 2])
    await api.put(`/rooms/${room.room_id}/seats/${seat}/bot`, { headers, data: {} })
  const started = await api.post(`/rooms/${room.room_id}/start`, { headers })
  expect(started.ok()).toBe(true)
  await page.goto(`/sala/${room.room_id}`)
  await expect(page).toHaveURL(`/partida/${room.room_id}`)
  // A member who opens the link again comes back too.
  await page.goto(`/unirse/${room.code}`)
  await button(page, text.join.action).click()
  await expect(page).toHaveURL(`/partida/${room.room_id}`)
})

test('the host changes the settings, and everybody confirms again', async ({ api, loginAs }) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const room = await createRoom(api, ana)
  await joinRoom(api, luis, room.code)
  const [host, friend] = [await loginAs(ana), await loginAs(luis)]
  await host.goto(`/sala/${room.room_id}`)
  await friend.goto(`/sala/${room.room_id}`)
  await button(friend, text.ready.action).click()
  await expect(place(host, 2)).toContainText(text.seats.ready)

  const { settings } = text
  await choose(host, { name: settings.board.fixed })
  await choose(host, { name: '3', exact: true })
  await expect(friend.getByText(settings.board.fixedText)).toBeVisible()
  await expect(friend.getByRole('listitem').filter({ hasText: /Lugar \d/ })).toHaveCount(3)
  await expect(place(host, 2)).toContainText(text.seats.notReady)
  // R-FIX-6
  await expect(friend.getByText(text.colour.noWhite)).toBeVisible()
  await expect(friend.getByRole('radio', { name: text.colour.names.white })).toBeDisabled()

  await host.getByLabel(settings.time.label).selectOption({ label: settings.time.none })
  await expect(friend.getByText(settings.time.none)).toBeVisible()
  await host.getByText(settings.bots.allow).click()
  await expect(button(host, text.seats.addBotAt(2))).toHaveCount(0)
})

/** The changes of this room that the page sends, and what the server answers, in their order. */
function changesOf(page: Page, roomId: string) {
  const happened: string[] = []
  const pathOf = (url: string) => url.split(`/rooms/${roomId}/`)[1]
  page.on('request', request => {
    if (request.method() === 'PUT') happened.push(`sent ${pathOf(request.url())}`)
  })
  page.on('response', response => {
    if (response.request().method() === 'PUT')
      happened.push(`${response.status()} ${pathOf(response.url())}`)
  })
  return happened
}
const inOrder = (...paths: string[]) => paths.flatMap(path => [`sent ${path}`, `200 ${path}`])

test('quick changes reach the server one after the other, and none undoes another', async ({
  api,
  authedPage: page,
  user,
}) => {
  const room = await createRoom(api, user)
  await page.goto(`/sala/${room.room_id}`)
  await expect(button(page, text.seats.addBotAt(1))).toBeVisible()
  const happened = changesOf(page, room.room_id)

  const release = await holdGame(room.room_id)
  try {
    await choose(page, { name: '3', exact: true })
    await button(page, text.seats.addBotAt(1)).click()
    // It keeps the first choice, although another change came between.
    await choose(page, { name: text.settings.board.fixed })
    expect(happened).toEqual(['sent settings'])
  } finally {
    await release()
  }
  // Two at once could be stored in any order, and the older one would undo the newer one.
  await expect.poll(() => happened).toEqual(inOrder('settings', 'seats/1/bot', 'settings'))
  const now = await api.get(`/rooms/${room.room_id}`, { headers: authHeaders(user) })
  expect(((await now.json()) as Room).settings).toMatchObject({ players: 3, board: 'fixed' })
})

test('changes keep their order when the page of the room is left and opened again', async ({
  api,
  authedPage: page,
  user,
}) => {
  const room = await createRoom(api, user)
  await page.goto('/')
  await page.locator(`a[href="/sala/${room.room_id}"]`).first().click()
  await expect(button(page, text.seats.addBotAt(1))).toBeVisible()
  const happened = changesOf(page, room.room_id)

  const release = await holdGame(room.room_id)
  try {
    await choose(page, { name: '3', exact: true })
    await choose(page, { name: text.settings.board.fixed })
    await page.goBack()
    await expect(button(page, text.seats.addBotAt(1))).toHaveCount(0)
    await page.goForward()
    await choose(page, { name: text.settings.board.variable })
    expect(happened).toEqual(['sent settings'])
  } finally {
    await release()
  }
  await expect.poll(() => happened).toEqual(inOrder('settings', 'settings', 'settings'))
  const now = await api.get(`/rooms/${room.room_id}`, { headers: authHeaders(user) })
  expect(((await now.json()) as Room).settings).toMatchObject({ players: 3, board: 'variable' })
})

test('the host moves on, removes a person and closes the room', async ({ api, loginAs }) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const room = await createRoom(api, ana)
  await joinRoom(api, luis, room.code)
  const [host, friend] = [await loginAs(ana), await loginAs(luis)]
  await host.goto(`/sala/${room.room_id}`)
  await friend.goto(`/sala/${room.room_id}`)

  await button(friend, text.seats.sitAt(3)).click()
  await expect(place(host, 4)).toContainText(luis.name)

  await button(host, text.seats.options(luis.name)).click()
  await button(host, text.seats.makeHost).click()
  await expect(friend.getByRole('heading', { name: text.yourTitle })).toBeVisible()

  await button(friend, text.seats.options(ana.name)).click()
  await button(friend, text.seats.remove).click()
  await button(friend, text.removing.confirm).click()
  await expect(place(friend, 1)).toContainText(text.seats.empty)
  // Removed: they are told, and come back only when the new host lets them.
  await expect(host.getByText(text.end.removed.title)).toBeVisible()
  await expect(host.getByRole('link', { name: text.end.back })).toHaveCount(0)
  await host.goto(`/unirse/${room.code}`)
  await expect(host.getByText(text.end.removed.text)).toBeVisible()
  await button(friend, text.removed.letBackName(ana.name)).click()
  await expect(friend.getByText(text.removed.title)).toHaveCount(0)
  await host.reload()
  await button(host, text.join.action).click()
  await expect(host.getByRole('heading', { name: text.title(luis.name) })).toBeVisible()

  await button(friend, text.close.action).click()
  await button(friend, text.close.confirm).click()
  await expect(friend).toHaveURL('/home')
  await expect(host.getByText(text.end.closed.title)).toBeVisible()
  await host.goto(`/unirse/${room.code}`)
  await expect(host.getByText(text.end.closed.title)).toBeVisible()
})

test('leaving gives the room to the next person', async ({ api, loginAs }) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const room = await createRoom(api, ana)
  await joinRoom(api, luis, room.code)
  const [host, friend] = [await loginAs(ana), await loginAs(luis)]
  await host.goto(`/sala/${room.room_id}`)
  await friend.goto(`/sala/${room.room_id}`)
  await expect(friend.getByRole('heading', { name: text.title(ana.name) })).toBeVisible()
  await button(host, text.leave.action).click()
  await expect(host).toHaveURL('/home')
  await expect(friend.getByRole('heading', { name: text.yourTitle })).toBeVisible()
  await expect(friend.getByText(text.seats.hostIsYou)).toBeVisible()
  // The games on the home page lead back to the room.
  await friend.goto('/home')
  // Public rooms of other people have rows there too.
  await friend.locator(`a[href="/sala/${room.room_id}"]`).click()
  await expect(friend).toHaveURL(`/sala/${room.room_id}`)
})

test('what happens on other devices shows here', async ({ api, authedPage: page, user }) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const { room_id: id, code } = await createRoom(api, ana)
  await joinRoom(api, user, code)
  await joinRoom(api, luis, code)
  await page.goto(`/sala/${id}`)
  const as = (who: typeof ana, data?: object) => ({ headers: authHeaders(who), data })
  const personOf = async (who: typeof ana) => {
    const room = (await (await api.get(`/rooms/${id}`, as(ana))).json()) as Room
    const people = room.seats.flatMap(({ occupant }) =>
      occupant.type === 'person' ? [occupant.player] : []
    )
    return people.find(({ display_name }) => display_name === who.name)!.user_id
  }

  await api.put(`/rooms/${id}/seat`, as(luis, { seat: 3 }))
  await api.put(`/rooms/${id}/colour`, as(luis, { colour: 'white' }))
  await expect(place(page, 4)).toContainText(luis.name)
  await expect(place(page, 4)).toContainText(text.colour.names.white)
  await api.put(
    `/rooms/${id}/settings`,
    as(ana, { board: 'fixed', players: 3, turn_seconds: 120, bots: null })
  )
  await expect(page.getByText(text.settings.time.value(120))).toBeVisible()
  await expect(place(page, 1)).toContainText(ana.name)
  await expect(place(page, 3)).toContainText(luis.name)
  await api.delete(`/rooms/${id}/players/${await personOf(luis)}`, as(ana))
  await expect(place(page, 3)).toContainText(text.seats.empty)
  // Out until the host says otherwise.
  const comeBack = () => api.post('/rooms/join', as(luis, { code }))
  expect((await comeBack()).status()).toBe(403)
  const removed = (await (await api.get(`/rooms/${id}/removed`, as(ana))).json()) as RemovedPerson[]
  expect(removed.map(({ display_name }) => display_name)).toEqual([luis.name])
  await api.delete(`/rooms/${id}/removed/${removed[0]!.id}`, as(ana))
  expect((await comeBack()).status()).toBe(200)
  await expect(place(page, 3)).toContainText(luis.name)
  await api.put(`/rooms/${id}/host`, as(ana, { user_id: await personOf(user) }))
  await expect(page.getByRole('heading', { name: text.yourTitle })).toBeVisible()
  await api.post(`/rooms/${id}/leave`, as(ana))
  await expect(place(page, 1)).toContainText(text.seats.empty)
  await api.delete(`/rooms/${id}`, as(user))
  await expect(page.getByText(text.end.closed.title)).toBeVisible()
})

test('equal names are told apart by their place', async ({ api, loginAs }) => {
  const [ana, one, two] = [
    await registerUser(api),
    await createGuest(api, 'Ana'),
    await createGuest(api, 'Ana'),
  ]
  const room = await createRoom(api, ana)
  await joinRoom(api, one, room.code)
  await joinRoom(api, two, room.code)
  const host = await loginAs(ana)
  await host.goto(`/sala/${room.room_id}`)
  await expect(
    host.getByText(
      text.begin.notReady([text.seats.withSeat('Ana', 1), text.seats.withSeat('Ana', 2)])
    )
  ).toBeVisible()
})

test.describe('a code that does not open the room says why, with a way on', () => {
  test('wrong, too short, and a room one is not in', async ({ api, authedPage: page }) => {
    await page.goto('/unirse/CDFGHJKM')
    await expect(page.getByText(text.end.wrongCode.title)).toBeVisible()
    await page.goto('/unirse/CDF')
    await expect(page.getByText(text.end.wrongCode.title)).toBeVisible()
    const room = await createRoom(api, await registerUser(api))
    await page.goto(`/sala/${room.room_id}`)
    await expect(page.getByText(text.end.notFound.title)).toBeVisible()
    await page.getByRole('link', { name: text.end.enterCode }).click()
    await page.getByLabel(text.start.join.label).fill('CDF')
    await button(page, text.start.join.action).click()
    await expect(page.getByText(text.start.join.incomplete)).toBeVisible()
  })

  test('full, and started', async ({ api, authedPage: page }) => {
    const ana = await registerUser(api)
    const room = await createRoom(api, ana, { players: 3, bots: null })
    const friends = [await registerUser(api), await registerUser(api)]
    for (const friend of friends) await joinRoom(api, friend, room.code)
    await page.goto(`/unirse/${room.code}`)
    await button(page, text.join.action).click()
    await expect(page.getByText(text.end.full.title)).toBeVisible()

    for (const friend of friends) {
      const response = await api.put(`/rooms/${room.room_id}/ready`, {
        headers: authHeaders(friend),
        data: { ready: true },
      })
      expect(response.ok()).toBe(true)
    }
    const started = await api.post(`/rooms/${room.room_id}/start`, { headers: authHeaders(ana) })
    expect(((await started.json()) as Room).game_id).toBeTruthy()
    await page.reload()
    await expect(page.getByText(text.end.started.title)).toBeVisible()
  })
})

test('too many wrong codes', async ({ api, loginAs }) => {
  const [guest, ana] = [await createGuest(api, 'Curiosa'), await registerUser(api)]
  const room = await createRoom(api, ana)
  for (let i = 0; i < 30; i++) {
    const wrong = await api.post('/rooms/join', {
      headers: authHeaders(guest),
      data: { code: 'CDFGHJKM' },
    })
    expect(wrong.status()).toBe(404)
  }
  const page = await loginAs(guest)
  await page.goto(`/unirse/${room.code}`)
  await expect(page.getByText(text.end.tooMany.title)).toBeVisible()
  // Somebody else at the same address is not locked out.
  await joinRoom(api, await createGuest(api), room.code)
})

test('the code field takes a link or a whole message', async ({ api, authedPage: page }) => {
  const { code } = await createRoom(api, await registerUser(api))
  const shown = `${code.slice(0, 4)} ${code.slice(4)}`
  await page.goto('/home')
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'])
  const field = page.getByLabel(text.start.join.label)
  for (const pasted of [
    `https://comarca.example/unirse/${code}`,
    `Hola, ¿juegas?\nJuguemos. Entra a mi sala: http://localhost:3000/unirse/${code}\nTe espero`,
    `El código es ${code.slice(0, 4)}–${code.slice(4)}, entra ya`,
    `\u00a0${code.toLowerCase()}.`,
  ]) {
    await field.fill('')
    await page.evaluate(value => navigator.clipboard.writeText(value), pasted)
    await field.press('ControlOrMeta+V')
    await expect(field).toHaveValue(shown)
  }
  // Also when it was not pasted, for example from the suggestions of a keyboard.
  await field.fill(`mi sala: ${code}`)
  await button(page, text.start.join.action).click()
  await expect(page).toHaveURL(`/unirse/${code}`)
  await page.goto('/home')
  await field.fill('esto no tiene ninguno')
  await button(page, text.start.join.action).click()
  await expect(page.getByText(text.start.join.incomplete)).toBeVisible()
})

test('the invitation says who invites and who is inside', async ({ api, authedPage: page }) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const room = await createRoom(api, ana)
  await page.goto(`/unirse/${room.code}`)
  await expect(page.getByRole('heading', { name: text.join.invitedBy(ana.name) })).toBeVisible()
  await expect(page.getByText(text.join.alone)).toBeVisible()
  await joinRoom(api, luis, room.code)
  await page.reload()
  await expect(page.getByText(text.join.inside([luis.name]))).toBeVisible()
  // Names and avatars, and nothing else that a stranger could use.
  const stranger = authHeaders(await createGuest(api))
  const seen = await api.post('/rooms/preview', { headers: stranger, data: { code: room.code } })
  const { host, others } = (await seen.json()) as RoomPreview
  for (const person of [host, ...others]) {
    expect(Object.keys(person).sort()).toEqual(['avatar', 'display_name'])
  }

  await button(page, text.join.action).click()
  await expect(page).toHaveTitle(new RegExp(`^${text.tab} `))
  await button(page, text.colour.choose).click()
  await expect(page.getByRole('radio', { name: text.colour.names.blue })).toBeFocused()
  // The Tab key meets the table before the invitation, as the eye does.
  const order = await page.evaluate(
    ([sit, copy]) => {
      const names = [...document.querySelectorAll('main button')].map(
        element => element.getAttribute('aria-label') ?? element.textContent
      )
      return [names.indexOf(sit!), names.indexOf(copy!)]
    },
    [text.seats.sitAt(3), text.invite.copyLink]
  )
  expect(order[0]).toBeGreaterThanOrEqual(0)
  expect(order[0]).toBeLessThan(order[1]!)
  // A broken address of a room says so, and nothing about invalid data.
  await page.goto('/sala/abc')
  await expect(page.getByText(text.end.notFound.title)).toBeVisible()
})

test('a new level changes the bots at the table', async ({ api, authedPage: page, user }) => {
  const room = await createRoom(api, user)
  await page.goto(`/sala/${room.room_id}`)
  await button(page, text.seats.addBotAt(1)).click()
  const { bots } = text.settings
  await expect(place(page, 2)).toContainText(text.seats.bot(bots.levels.medium))
  await page.getByLabel(bots.level).selectOption('hard')
  await expect(place(page, 2)).toContainText(text.seats.bot(bots.levels.hard))
})

test('the room opens by itself after an outage', async ({ api, authedPage: page, user }) => {
  const room = await createRoom(api, user)
  const again = await loginUser(api, user.email, user.password)
  const signInAgain = (token: string) =>
    page.evaluate(
      ([key, newValue]) => {
        localStorage.setItem(key!, newValue!)
        window.dispatchEvent(new StorageEvent('storage', { key: key!, newValue }))
      },
      [AUTH_TOKEN_KEY, token]
    )
  await page.goto(`/sala/${room.room_id}`)
  await expect(button(page, text.invite.copyLink)).toBeVisible()
  // Another session in this tab: the page has to ask again who the user is, and nobody answers.
  await page.context().setOffline(true)
  await signInAgain(again)
  expect(await storedToken(page)).toBe(again)
  await expect(page.getByText(text.end.failed.title)).toBeVisible()
  await expect(button(page, text.end.retry)).toBeVisible()
  await page.context().setOffline(false)
  await expect(button(page, text.invite.copyLink)).toBeVisible()
})

test.describe('large text and phones on their side', () => {
  const LONG = 'Maximiliano Wwwwwwww'

  for (const [size, width, height] of [
    ['200%', 360, 740],
    ['150%', 360, 740],
    ['200%', 844, 390],
  ] as const) {
    test(`the room at ${size} on ${width}x${height}`, async ({ api, loginAs }) => {
      const people = []
      for (let i = 0; i < 4; i++) people.push(await createGuest(api, LONG))
      const room = await createRoom(api, people[0]!)
      for (const friend of people.slice(1)) await joinRoom(api, friend, room.code)
      const page = await loginAs(people[0]!)
      await page.setViewportSize({ width, height })
      await page.goto(`/sala/${room.room_id}`)
      await expect(button(page, text.invite.copyLink)).toBeVisible()
      await page.evaluate(value => {
        document.documentElement.style.fontSize = value
      }, size)

      // Nothing sticks out: neither the page, nor a word in it.
      await expect(async () => {
        const wide = await page.evaluate(() =>
          [document.documentElement, ...document.querySelectorAll('main li, main p, main span')]
            .filter(element => element.checkVisibility() && !element.closest('.sr-only'))
            .filter(element => element.getBoundingClientRect().right > window.innerWidth)
            .map(element => element.textContent?.slice(0, 40))
        )
        expect(wide).toEqual([])
        expect(
          await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
        ).toBeLessThanOrEqual(0)
      }).toPass()
      // The bar with the main action does not hide the room, and can still be reached.
      const start = button(page, text.begin.action)
      await start.scrollIntoViewIfNeeded()
      await expect(start).toBeInViewport({ ratio: 1 })
      await button(page, text.seats.options(text.seats.withSeat(LONG, 2))).click()
      await expect(button(page, text.seats.remove)).toBeInViewport({ ratio: 1 })
    })
  }

  test('a guest on a phone on its side gets in and sees their seat', async ({ api, browser }) => {
    const people = [await registerUser(api), await createGuest(api), await createGuest(api)]
    const room = await createRoom(api, people[0]!)
    for (const friend of people.slice(1)) await joinRoom(api, friend, room.code)
    const phone = await browser.newContext({ viewport: { width: 844, height: 390 } })
    const page = await phone.newPage()
    await page.goto(`/unirse/${room.code}`)
    await expect(button(page, t.auth.guest.submit)).toBeInViewport({ ratio: 1 })
    await button(page, t.auth.guest.submit).click()
    await expect(button(page, text.join.action)).toBeInViewport({ ratio: 1 })
    await button(page, text.join.action).click()
    await expect(place(page, 4)).toContainText(text.seats.you)
    await expect(button(page, text.ready.action)).toBeInViewport({ ratio: 1 })
    const seat = await place(page, 4).getByText(text.seats.you).boundingBox()
    const bar = await button(page, text.ready.action).boundingBox()
    expect(seat!.y + seat!.height).toBeLessThan(bar!.y)
    await phone.close()
  })
})

test('who plays already goes back into that game', async ({ api, authedPage: page, user }) => {
  const mine = await createRoom(api, user, { players: 3 })
  const headers = authHeaders(user)
  for (const seat of [1, 2])
    await api.put(`/rooms/${mine.room_id}/seats/${seat}/bot`, { headers, data: {} })
  expect((await api.post(`/rooms/${mine.room_id}/start`, { headers })).ok()).toBe(true)
  const other = await createRoom(api, await registerUser(api))
  await page.goto(`/unirse/${other.code}`)
  await button(page, text.join.action).click()
  const back = page.getByRole('link', { name: text.end.openGame })
  await expect(back).toHaveAttribute('href', `/partida/${mine.room_id}`)
  await back.click()
  await expect(page).toHaveURL(`/partida/${mine.room_id}`)
})

test('a private game: the arrow keeps the seat, and abandoning it asks first', async ({
  api,
  authedPage: page,
  user,
}) => {
  const leaving = t.matchmaking.leaveGame
  const mine = await createRoom(api, user, { players: 3 })
  const headers = authHeaders(user)
  for (const seat of [1, 2])
    await api.put(`/rooms/${mine.room_id}/seats/${seat}/bot`, { headers, data: {} })
  expect((await api.post(`/rooms/${mine.room_id}/start`, { headers })).ok()).toBe(true)

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto(`/partida/${mine.room_id}`)
  await page.getByRole('link', { name: t.game.screen.leaveKeepingSeat }).click()
  await expect(page).toHaveURL('/home')
  await expect(page.getByRole('heading', { name: t.home.games.open })).toBeVisible()

  // The home page refuses another room, and leads to the game.
  await button(page, text.start.create.action).click()
  await page.getByRole('link', { name: text.end.openGame }).click()
  await expect(page).toHaveURL(`/partida/${mine.room_id}`)

  // The question stays when the window gets another layout, in both directions.
  const question = page.getByRole('alertdialog', { name: leaving.title })
  await button(page, leaving.action).click()
  await expect(question).toContainText(leaving.privateAloneText)
  for (const width of [1000, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    await expect(question).toBeVisible()
  }
  await button(page, leaving.cancel).click()
  await expect(question).toBeHidden()

  await page.setViewportSize({ width: 390, height: 844 })
  await button(page, t.game.screen.tableTalk).click()
  await button(page, leaving.action).click()
  await button(page, leaving.confirm).click()
  await expect(page).toHaveURL('/home')
  await expect(page.getByRole('heading', { name: t.home.games.open })).toBeHidden()
  await button(page, text.start.create.action).click()
  await expect(page).toHaveURL(/\/sala\//)
})

test('a change that does not go through says so', async ({ api, authedPage: page, user }) => {
  const room = await createRoom(api, user)
  await page.goto(`/sala/${room.room_id}`)
  await expect(button(page, text.seats.addBotAt(1))).toBeVisible()
  await page.context().setOffline(true)
  await button(page, text.seats.addBotAt(1)).click()
  await expect(errorToast(page)).toContainText(text.failed.addBot)
  await page.context().setOffline(false)
  await button(page, text.seats.addBotAt(1)).click()
  await button(page, text.seats.removeBotAt(1)).click()
  await expect(place(page, 2)).toContainText(text.seats.empty)
})
