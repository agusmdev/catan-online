/** Public rooms: from the switch of the host to the list on the home page of a stranger. */
import { test, expect, authHeaders, createGuest, createRoom, type Page } from './fixtures'
import { t } from '../src/i18n/es'
import type { PublicRoomsPage } from '../src/types/room'
import type { Spectators } from '../src/types/spectator'

const text = t.room.public
const SIZES = [
  [360, 740],
  [1440, 900],
] as const

const row = (page: Page, title: string, host: string) =>
  page
    .getByRole('region', { name: title })
    .getByRole('listitem')
    .filter({ hasText: t.room.title(host) })

async function expectNoOverflow(page: Page) {
  const [content, window] = await page.evaluate(() => [
    document.documentElement.scrollWidth,
    document.documentElement.clientWidth,
  ])
  expect(content).toBeLessThanOrEqual(window)
}

test('a stranger finds a public room, joins it, and another one watches the game', async ({
  api,
  loginAs,
}, info) => {
  test.setTimeout(90_000)
  const ana = await createGuest(api)
  const [beto, eva] = await Promise.all([createGuest(api, 'Beto'), createGuest(api, 'Eva')])
  const settings = { players: 3, bots: 'easy' } as const
  const { room_id } = await createRoom(api, ana, settings)
  const [host, friend, watcher] = await Promise.all([loginAs(ana), loginAs(beto), loginAs(eva)])
  await Promise.all([host.goto(`/sala/${room_id}`), friend.goto('/home'), watcher.goto('/home')])

  // Private until the host says so. It then lets people watch too.
  const open = host.getByRole('switch', { name: text.setting.allow })
  await expect(open).not.toBeChecked()
  await expect(friend.getByRole('heading', { name: text.list.title })).toBeVisible()
  await expect(row(friend, text.list.toJoin, ana.name)).toHaveCount(0)
  await open.click()
  await expect(host.getByText(text.setting.on)).toBeVisible()
  await expect(open).toBeChecked()
  await expect(host.getByRole('switch', { name: t.spectator.setting.allow })).toBeChecked()
  await expect(host.getByText(t.spectator.setting.on(2, true))).toBeVisible()

  const setting = await api.get(`/rooms/${room_id}/spectators`, { headers: authHeaders(ana) })
  expect(((await setting.json()) as Spectators).public).toBe(true)

  // The list looks again by itself.
  const found = row(friend, text.list.toJoin, ana.name)
  await expect(found).toContainText(text.list.free(2, 3), { timeout: 20_000 })
  for (const [width, height] of SIZES) {
    await friend.setViewportSize({ width, height })
    await host.setViewportSize({ width, height })
    await expectNoOverflow(friend)
    await expectNoOverflow(host)
    await friend.screenshot({ path: info.outputPath(`home-${width}.png`), fullPage: true })
    await host.screenshot({ path: info.outputPath(`room-${width}.png`), fullPage: true })
  }
  await found.getByRole('link').click()
  await friend.getByRole('button', { name: t.room.join.action }).click()
  await expect(friend).toHaveURL(`/sala/${room_id}`)
  await expect(friend.getByText(text.setting.on)).toBeVisible()

  // The game begins, and the room moves to the ones to watch.
  const send = async (path: string, user: typeof ana, data: object, method: 'put' | 'post') => {
    const answer = await api[method](`/rooms/${room_id}/${path}`, {
      headers: authHeaders(user),
      data,
    })
    expect(answer.ok(), await answer.text()).toBe(true)
  }
  await send('ready', beto, { ready: true }, 'put')
  await send('seats/2/bot', ana, {}, 'put')
  await send('start', ana, {}, 'post')
  const game = row(watcher, text.list.toWatch, ana.name)
  await expect(game).toContainText(text.list.playing(2, 1), { timeout: 20_000 })
  await expect(row(watcher, text.list.toJoin, ana.name)).toHaveCount(0)
  await watcher.screenshot({ path: info.outputPath('watch.png'), fullPage: true })
  await game.getByRole('link').click()
  await expect(watcher).toHaveURL(`/partida/${room_id}`, { timeout: 20_000 })
})

test('the host takes the room out of the list again', async ({ api, loginAs }) => {
  const [ana, beto] = await Promise.all([createGuest(api), createGuest(api)])
  const { room_id, code } = await createRoom(api, ana)
  const isListed = async () => {
    const headers = authHeaders(beto)
    const answer = await api.get('/rooms/public?started=false&size=100', { headers })
    return ((await answer.json()) as PublicRoomsPage).items.some(room => room.code === code)
  }
  const choice = { headers: authHeaders(ana), data: { public: true } }
  expect((await api.put(`/rooms/${room_id}/public`, choice)).ok()).toBe(true)
  expect(await isListed()).toBe(true)

  const host = await loginAs(ana)
  await host.goto(`/sala/${room_id}`)
  const open = host.getByRole('switch', { name: text.setting.allow })
  await expect(open).toBeChecked()
  await open.click()
  await expect(host.getByText(text.setting.off)).toBeVisible()
  await expect.poll(isListed).toBe(false)
})
