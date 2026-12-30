/** Watching a private game without a seat, on the real server. Its delay here is 2 s. */
import {
  test,
  expect,
  authHeaders,
  createGuest,
  createRoom,
  gamePage,
  joinRoom,
  userId,
  type APIRequestContext,
  type Page,
  type TestUser,
} from './fixtures'
import { t } from '../src/i18n/es'
import type { Spectators } from '../src/types/spectator'

const text = t.spectator
const SIZES = [
  [360, 740],
  [844, 390],
  [768, 1024],
  [1440, 900],
] as const

const ok = async (response: Promise<{ ok: () => boolean; text: () => Promise<string> }>) => {
  const answer = await response
  expect(answer.ok(), await answer.text()).toBe(true)
}

/** A room for three on the fixed board, with everybody inside. */
async function fill(api: APIRequestContext) {
  const [host, ...friends] = await Promise.all([1, 2, 3].map(() => createGuest(api)))
  const settings = { board: 'fixed', players: 3, turn_seconds: null, bots: null } as const
  const { room_id, code } = await createRoom(api, host, settings)
  for (const friend of friends) await joinRoom(api, friend, code)
  return { host, friends, room_id, code }
}

async function start(
  api: APIRequestContext,
  room: { host: TestUser; friends: TestUser[]; room_id: string }
) {
  for (const friend of room.friends) {
    const data = { ready: true }
    await ok(api.put(`/rooms/${room.room_id}/ready`, { headers: authHeaders(friend), data }))
  }
  await ok(api.post(`/rooms/${room.room_id}/start`, { headers: authHeaders(room.host) }))
}

/** What the server tells somebody in the room about who watches. */
async function spectators(api: APIRequestContext, user: TestUser, roomId: string) {
  const answer = await api.get(`/rooms/${roomId}/spectators`, { headers: authHeaders(user) })
  expect(answer.ok(), await answer.text()).toBe(true)
  return (await answer.json()) as Spectators
}

/** The answer to somebody who asks to watch with the code: null, or why not. */
async function refusal(api: APIRequestContext, user: TestUser, code: string) {
  const answer = await api.post('/rooms/watch', { headers: authHeaders(user), data: { code } })
  return answer.ok() ? null : ((await answer.json()) as { error_code: string }).error_code
}

/** Every message about a game that this page gets from now on. */
function gameMessages(page: Page) {
  const messages: { type: string; view: { type: string } }[] = []
  page.on('websocket', socket =>
    socket.on('framereceived', ({ payload }) => {
      const message = JSON.parse(String(payload)) as (typeof messages)[number]
      if ('view' in message) messages.push(message)
    })
  )
  return messages
}

/** Nothing sticks out of the window, and nothing lies outside it. */
async function expectNoOverflow(page: Page) {
  const [content, window] = await page.evaluate(() => [
    document.documentElement.scrollWidth,
    document.documentElement.clientWidth,
  ])
  expect(content).toBeLessThanOrEqual(window)
}

/** A running game that people may watch, and the page of a friend who does, with the code. */
async function watched(api: APIRequestContext, loginAs: (user: TestUser) => Promise<Page>) {
  const room = await fill(api)
  const headers = authHeaders(room.host)
  await ok(api.put(`/rooms/${room.room_id}/spectators`, { headers, data: { allowed: true } }))
  await start(api, room)
  const eva = await createGuest(api, 'Eva Mira')
  const [host, watcher] = await Promise.all([loginAs(room.host), loginAs(eva)])
  const received = gameMessages(watcher)
  await Promise.all([host.goto(`/partida/${room.room_id}`), watcher.goto(`/mirar/${room.code}`)])
  await expect(watcher).toHaveURL(`/partida/${room.room_id}`, { timeout: 20_000 })
  for (const page of [host, watcher]) await expect(gamePage(page).board).toBeVisible()
  return { ...room, eva, received, pages: { host, watcher } }
}

/** What the host taps to see who watches. It asks the server every 10 s. */
const watchers = (host: Page, count: number) =>
  host.getByRole('button', { name: text.watchers.count(count, 2) })
const LOOK_AGAIN = { timeout: 20_000 }

// Each has several people with a browser each, on a real game.
test.describe.configure({ timeout: 90_000 })

test('the host allows it, and the page of a friend opens the game by itself', async ({
  api,
  loginAs,
}, info) => {
  const room = await fill(api)
  const eva = await createGuest(api, 'Eva Mira')
  const [host, watcher] = await Promise.all([loginAs(room.host), loginAs(eva)])

  // Off at first. The host turns it on, and everybody in the room reads it.
  await Promise.all([host.goto(`/sala/${room.room_id}`), watcher.goto(`/mirar/${room.code}`)])
  await expect(watcher.getByText(t.room.end.noSpectators.title)).toBeVisible()
  expect(await refusal(api, eva, room.code)).toBe('spectators_not_allowed')
  const allow = host.getByRole('switch', { name: text.setting.allow })
  await expect(allow).not.toBeChecked()
  await allow.click()
  await expect(host.getByText(text.setting.on(2))).toBeVisible()
  await expect(allow).toBeChecked()
  expect((await spectators(api, room.friends[0], room.room_id)).allowed).toBe(true)
  for (const [width, height] of [SIZES[0], SIZES[3]]) {
    await host.setViewportSize({ width, height })
    await expectNoOverflow(host)
    await host.screenshot({ path: info.outputPath(`room-${width}.png`), fullPage: true })
  }

  // The friend opens the invitation and only wants to watch.
  await watcher.setViewportSize({ width: 360, height: 740 })
  await watcher.goto(`/unirse/${room.code}`)
  await expect(watcher.getByRole('link', { name: text.join.justWatch })).toBeVisible()
  await watcher.screenshot({ path: info.outputPath('join.png') })
  await watcher.getByRole('link', { name: text.join.justWatch }).click()
  await expect(watcher).toHaveURL(`/mirar/${room.code}`)
  await expect(watcher.getByText(text.wait.title)).toBeVisible()
  await watcher.screenshot({ path: info.outputPath('wait.png') })

  await start(api, room)
  await expect(watcher).toHaveURL(`/partida/${room.room_id}`, { timeout: 20_000 })
  await expect(gamePage(watcher).board).toBeVisible()
  await expect(watcher.getByText(text.table.title)).toBeVisible()
})

test('who watches sees each move late, and nobody’s cards', async ({ api, loginAs }) => {
  const { pages, received, eva, ...room } = await watched(api, loginAs)
  const { host, watcher } = pages
  await expect(gamePage(watcher).hand).toHaveCount(0)
  await expect(gamePage(watcher).roll).toHaveCount(0)
  await expect(watchers(host, 1)).toBeVisible(LOOK_AGAIN)

  // The host plays, and the friend sees it later than another player.
  const player = await loginAs(room.friends[0])
  await player.goto(`/partida/${room.room_id}`)
  await expect(player.getByText(text.watchers.count(1, 2))).toBeAttached()
  for (const page of [player, watcher]) {
    await page.setViewportSize({ width: 1440, height: 900 })
    // The log is a rolled scroll here: its list is there only once it is open.
    await page.getByRole('button', { name: new RegExp(`^${t.game.screen.log}`) }).click()
    await expect(page.getByRole('region', { name: t.status.log.title }).first()).toBeVisible()
  }
  const rolled = (page: Page) =>
    page
      .getByRole('region', { name: t.status.log.title })
      .getByRole('listitem')
      .filter({ hasText: room.host.name })
  await gamePage(host).roll.click()
  await expect(rolled(player).first()).toBeVisible()
  const seen = Date.now()
  await expect(rolled(watcher)).toHaveCount(0)
  await expect(rolled(watcher).first()).toBeVisible()
  expect(Date.now() - seen).toBeGreaterThan(1500)

  // No message to the friend has cards that only one player may see (O-VIEW-2).
  expect(received.length).toBeGreaterThan(1)
  for (const message of received) {
    expect(message.view.type).toBe('spectator')
    expect(message.view).not.toHaveProperty('own')
  }
  // The host reads who watches, and the others only how many.
  const { people, watching } = await spectators(api, room.host, room.room_id)
  expect(people?.map(person => person.display_name)).toEqual([eva.name])
  expect(watching).toBe(1)
  expect((await spectators(api, room.friends[0], room.room_id)).people).toBeNull()
})

test('the table fits every screen for who watches, and for the host', async ({
  api,
  loginAs,
}, info) => {
  const { host, watcher } = (await watched(api, loginAs)).pages
  await expect(watchers(host, 1)).toBeVisible(LOOK_AGAIN)
  for (const [width, height] of SIZES) {
    await watcher.setViewportSize({ width, height })
    await expect(watcher.getByText(text.table.title)).toBeInViewport({ ratio: 1 })
    await expect(watcher.getByText(text.table.delay(2))).toBeInViewport({ ratio: 1 })
    await expect(gamePage(watcher).board).toBeInViewport()
    await expectNoOverflow(watcher)
    await watcher.screenshot({ path: info.outputPath(`watching-${width}.png`) })
    await host.setViewportSize({ width, height })
    await expect(watchers(host, 1)).toBeInViewport({ ratio: 1 })
    await host.screenshot({ path: info.outputPath(`playing-${width}.png`) })
  }
})

test('the host takes one out, and then everybody', async ({ api, loginAs }, info) => {
  const { pages, eva, ...room } = await watched(api, loginAs)
  const { host, watcher } = pages

  // A late friend finds the door closed for players, and open to watch.
  const late = await loginAs(await createGuest(api))
  await late.goto(`/unirse/${room.code}`)
  await expect(late.getByRole('link', { name: text.join.action })).toBeVisible()
  await expect(late.getByRole('button', { name: t.room.join.action })).toHaveCount(0)
  await late.screenshot({ path: info.outputPath('late.png') })
  await late.getByRole('link', { name: text.join.action }).click()
  await expect(gamePage(late).board).toBeVisible()

  await host.setViewportSize({ width: 360, height: 740 })
  await watchers(host, 2).click(LOOK_AGAIN)
  await expect(host.getByText(eva.name)).toBeVisible()
  await host.screenshot({ path: info.outputPath('people.png') })
  await host.getByRole('button', { name: text.watchers.removeName(eva.name) }).click()
  await expect(watcher.getByText(t.connection.watchingEnded.title)).toBeVisible()
  await expect(gamePage(watcher).board).toHaveCount(0)
  await watcher.screenshot({ path: info.outputPath('ended.png') })
  await expect(gamePage(late).board).toBeVisible()

  // The code does not let her back in, and to take her out again changes nothing.
  expect(await refusal(api, eva, room.code)).toBe('removed_from_room')
  await watcher.goto(`/mirar/${room.code}`)
  await expect(watcher.getByText(t.connection.watchingEnded.description)).toBeVisible()
  await expect(watcher.getByRole('link', { name: t.room.end.create })).toBeVisible()
  await watcher.screenshot({ path: info.outputPath('removed.png') })
  const seat = `/rooms/${room.room_id}/spectators/${await userId(api, eva)}`
  await ok(api.delete(seat, { headers: authHeaders(room.host) }))

  await host.getByRole('button', { name: text.watchers.stop }).click()
  await host.getByRole('button', { name: text.watchers.stopConfirm, exact: true }).click()
  await expect(late.getByText(t.connection.watchingEnded.title)).toBeVisible()
  await expect(host.getByRole('button', { name: /retraso/ })).toHaveCount(0)
  expect(await spectators(api, room.host, room.room_id)).toMatchObject({
    allowed: false,
    watching: 0,
  })
})
