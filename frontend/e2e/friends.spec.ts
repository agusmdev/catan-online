/** Friends, invitations and rematches, between people with a browser each. */
import { t } from '../src/i18n/es'
import type { FriendRequest, Page as List, RoomInvitation } from '../src/types/friends'
import type { Game } from '../src/types/game'
import {
  test,
  expect,
  askFriend,
  authHeaders,
  befriend,
  createGuest,
  createRoom,
  errorToast,
  friendCode,
  gamePage,
  inviteFriend,
  joinRoom,
  profileLink,
  registerUser,
  startGame,
  userId,
  type APIRequestContext,
  type Locator,
  type Page,
  type TestUser,
} from './fixtures'

const text = t.friends
const button = (scope: Page | Locator, name: string) =>
  scope.getByRole('button', { name, exact: true })
const toast = (page: Page, message: string) =>
  page.locator('[data-sonner-toast]').filter({ hasText: message })
const notice = (page: Page) => page.getByRole('region', { name: text.invitations.title })
/** The link in the header, which counts who waits. */
const friendsLink = (page: Page, waiting = 0) =>
  page.getByRole('navigation').getByRole('link', { name: text.open(waiting), exact: true })

/** Registers people and makes the first one a friend of all others. */
async function friends(api: APIRequestContext, count = 2): Promise<TestUser[]> {
  const users: TestUser[] = []
  for (let i = 0; i < count; i++) users.push(await registerUser(api))
  for (const other of users.slice(1)) await befriend(api, users[0], other)
  return users
}

async function items<Item>(api: APIRequestContext, user: TestUser, path: string) {
  const response = await api.get(path, { headers: authHeaders(user) })
  expect(response.ok()).toBe(true)
  return ((await response.json()) as List<Item>).items
}

/** What the page of friends says about the only friend. */
const presenceOnPage = (page: Page) => page.getByRole('main').getByRole('listitem')

/** Two people on the home page: one types the code of the other, who accepts. Both are in a game. */
async function becomeFriends(
  api: APIRequestContext,
  [ana, luis]: TestUser[],
  [host, friend]: Page[]
) {
  await host.goto('/home')
  await friend.goto('/home')
  await expect(friendsLink(friend)).toBeVisible()
  await friendsLink(host).click()
  await expect(host).toHaveURL('/amigos')
  await expect(host.getByText(text.list.empty.title)).toBeVisible()

  // With the keyboard alone, as somebody heard the code.
  const code = await friendCode(api, luis)
  await host.getByLabel(text.add.label).fill('abc')
  await host.keyboard.press('Enter')
  await expect(host.getByText(text.add.incomplete)).toBeVisible()
  await host.getByLabel(text.add.label).fill(`${code.slice(0, 6)}-${code.slice(6)}`.toLowerCase())
  await host.keyboard.press('Enter')
  await expect(button(host, text.requests.withdrawName(luis.name))).toBeVisible()

  // The other one hears of it at once, on another page.
  await expect(friendsLink(friend, 1)).toBeVisible()
  await button(toast(friend, text.news.asked(ana.name)), text.news.see).click()
  await button(friend, text.requests.acceptName(ana.name)).click()
  await expect(toast(host, text.news.added(luis.name))).toBeVisible()
  await expect(presenceOnPage(host)).toContainText(text.list.presence.in_game)
  await expect(friendsLink(friend)).toBeVisible()
}

test('an invitation brings a friend from any page into the room', async ({ api, loginAs }) => {
  const [ana, luis] = await friends(api)
  const [host, friend] = [await loginAs(ana), await loginAs(luis)]
  await friend.goto('/perfil')
  await host.goto('/home')
  await button(host, t.room.start.create.action).click()
  await button(host, text.invite.open).click()
  const sheet = host.getByRole('dialog', { name: text.invite.title })
  await button(sheet, text.invite.actionName(luis.name)).click()
  await expect(sheet.getByText(text.invite.sent)).toBeVisible()
  await expect(notice(friend)).toContainText(text.invitations.from(ana.name))
  await button(friend, text.invitations.enterName(ana.name)).click()
  await expect(friend).toHaveURL(new URL(host.url()).pathname)
  await expect(notice(friend)).toBeHidden()
  await expect(sheet.getByText(text.invite.inside)).toBeVisible()
})

test('hides, declines, withdraws, removes, and changes the code', async ({ api, loginAs }) => {
  const [luis, ana, eva] = await friends(api, 3)
  const page = await loginAs(luis)
  await inviteFriend(api, ana, luis, await createRoom(api, ana))
  await inviteFriend(api, eva, luis, await createRoom(api, eva))
  const [invitation] = (await items<RoomInvitation>(api, luis, '/friends/invitations')).filter(
    ({ player }) => player.display_name === ana.name
  )
  await page.goto('/home')
  await expect(notice(page)).toContainText(text.invitations.from(eva.name))
  await button(page, text.invitations.hide).click()
  await expect(notice(page)).toBeHidden()

  // Hidden is not declined: the page of friends has them all.
  await friendsLink(page, 2).click()
  await button(page, text.invitations.declineName(ana.name)).click()
  await expect(page.getByText(text.invitations.from(ana.name))).toBeHidden()
  await expect(page.getByText(text.invitations.from(eva.name))).toBeVisible()
  const left = await items<RoomInvitation>(api, luis, '/friends/invitations')
  expect(left.map(({ player }) => player.display_name)).toEqual([eva.name])
  const headers = authHeaders(luis)
  const again = [
    api.post(`/friends/invitations/${invitation.id}/decline`, { headers }),
    api.post(`/friends/invitations/${invitation.id}/accept`, { headers }),
  ]
  expect((await Promise.all(again)).map(answer => answer.status())).toEqual([204, 404])

  await button(page, text.remove.action(ana.name)).click()
  await button(page.getByRole('alertdialog'), text.remove.confirm).click()
  await expect(button(page, text.remove.action(ana.name))).toBeHidden()
  expect(await items(api, ana, '/friends')).toEqual([])

  const [pia, leo] = [await registerUser(api), await registerUser(api)]
  await askFriend(api, pia, luis)
  await button(page, text.requests.declineName(pia.name)).click()
  await expect(page.getByText(text.requests.received)).toBeHidden()
  const declined = `/friends/requests/${await userId(api, pia)}/decline`
  expect((await api.post(declined, { headers })).status()).toBe(404) // Nothing is left to answer.
  await page.getByLabel(text.add.label).fill(await friendCode(api, leo))
  await button(page, text.add.action).click()
  await button(page, text.requests.withdrawName(leo.name)).click()
  await expect(page.getByText(text.requests.sent)).toBeHidden()
  expect(await items<FriendRequest>(api, leo, '/friends/requests')).toEqual([])
  const withdrawn = `/friends/requests/${await userId(api, leo)}`
  expect((await api.delete(withdrawn, { headers })).status()).toBe(404)

  const before = await friendCode(api, luis)
  await button(page, text.code.renew).click()
  await button(page.getByRole('alertdialog'), text.code.renew).click()
  await expect(page.getByRole('alertdialog')).toBeHidden()
  const after = await friendCode(api, luis)
  expect(after).not.toBe(before)
  await expect(page.getByText(text.code.spelled(after))).toBeAttached()
})

test('an invitation during a lost connection is there when it comes back', async ({
  api,
  loginAs,
}) => {
  const [ana, luis] = await friends(api)
  const page = await loginAs(luis)
  await page.goto('/home')
  // In the list of the others, "online" means that the socket is open.
  const presence = async () =>
    (await items<{ presence: string }>(api, ana, '/friends')).map(friend => friend.presence)
  await expect.poll(presence).toEqual(['online'])
  await page.context().setOffline(true)
  const room = await createRoom(api, ana)
  await inviteFriend(api, ana, luis, room)
  await expect(notice(page)).toBeHidden()
  await page.context().setOffline(false)
  await expect(notice(page)).toBeVisible({ timeout: 20_000 })
  // And it goes away by itself when the room closes.
  await api.delete(`/rooms/${room.room_id}`, { headers: authHeaders(ana) })
  await expect(notice(page)).toBeHidden()
})

test('whom the host removed comes back with an invitation of the host alone', async ({
  api,
  loginAs,
}) => {
  const [ana, luis] = await friends(api)
  const page = await loginAs(luis)
  await page.goto('/home')
  const other = await createRoom(api, ana)
  await joinRoom(api, luis, other.code)
  const eva = await registerUser(api)
  await joinRoom(api, eva, other.code)
  await befriend(api, eva, luis)
  const seat = `/rooms/${other.room_id}/players/${await userId(api, luis)}`
  await api.delete(seat, { headers: authHeaders(ana) })
  const [host, member] = [await loginAs(ana), await loginAs(eva)]
  for (const who of [host, member]) {
    await who.goto(`/sala/${other.room_id}`)
    await button(who, text.invite.open).click()
  }
  await button(member, text.invite.actionName(luis.name)).click()
  await expect(errorToast(member)).toContainText(t.errors.byCode.only_host_can_invite)
  await button(host, text.invite.actionName(luis.name)).click()
  await expect(host.getByText(text.invite.sent)).toBeVisible()
  await host.keyboard.press('Escape')
  await expect(host.getByText(t.room.removed.title)).toBeHidden()
  await button(page, text.invitations.enterName(ana.name)).click()
  await expect(page).toHaveURL(`/sala/${other.room_id}`)
})

test('in a game, news wait at the edge and move nothing (WS-NEWS-5)', async ({ api, loginAs }) => {
  const [luis, ana] = await friends(api)
  const [eva, pia] = [await registerUser(api), await registerUser(api)]
  const gameId = await startGame(api, [luis, eva, pia])
  const page = await loginAs(luis)
  await page.setViewportSize({ width: 360, height: 740 })
  await page.goto(`/partida/${gameId}`)
  const { board, hand } = gamePage(page)
  await expect(board).toBeVisible()
  await expect(hand).toBeVisible()
  const places = () => Promise.all([board.boundingBox(), hand.boundingBox()])
  const before = await places()

  await inviteFriend(api, ana, luis, await createRoom(api, ana))
  await askFriend(api, eva, luis)
  const news = text.news.inGame(2)
  await expect(button(page, `${t.game.screen.tableTalk}. ${news}`)).toBeVisible()
  expect(await places()).toEqual(before)
  await expect(notice(page)).toBeHidden()
  await expect(page.locator('[data-sonner-toast]')).toHaveCount(0)
  await expect(page.getByRole('dialog')).toHaveCount(0)

  await button(page, `${t.game.screen.tableTalk}. ${news}`).click()
  await expect(page.getByText(text.invitations.playing)).toBeVisible()
  await expect(button(page, text.invitations.enterName(ana.name))).toBeHidden()
  await button(page, text.requests.acceptName(eva.name)).click()
  await expect(button(page, text.requests.acceptName(eva.name))).toBeHidden()
  await page.keyboard.press('Escape')

  await page.setViewportSize({ width: 1440, height: 900 })
  await button(page, text.news.inGame(1)).click()
  const sheet = page.getByRole('dialog', { name: text.news.title })
  await button(sheet, text.invitations.declineName(ana.name)).click()
  await expect(sheet).toBeHidden()
  await expect(button(page, text.news.inGame(1))).toBeHidden()
})

test('people become friends with a code, and the same people play again', async ({
  api,
  loginAs,
}) => {
  test.setTimeout(120_000)
  const [ana, luis, eva] = [
    await registerUser(api),
    await registerUser(api),
    await registerUser(api),
  ]
  const marta = await createGuest(api)
  const gameId = await startGame(api, [ana, luis, marta, eva])
  const [first, second, guest] = await Promise.all([ana, luis, marta].map(loginAs))
  // While somebody has the game open it goes on, however long the others take.
  const fourth = await loginAs(eva)
  await fourth.goto(`/partida/${gameId}`)
  await expect(gamePage(fourth).board).toBeVisible()
  await becomeFriends(api, [ana, luis], [first, second])
  // Then nobody has it open for a while, so the server stops it (WS-AWAY-6).
  await fourth.close()
  await guest.goto('/amigos')
  await expect(guest.getByText(text.guest.can)).toBeVisible()
  const ended = async () =>
    (await items<Game>(api, ana, '/games?status__in=aborted')).map(({ id }) => id)
  await expect.poll(ended, { timeout: 45_000, intervals: [1000] }).toEqual([gameId])
  // The open list asks every 20 s; opened again, it asks at once.
  await first.goto('/amigos')
  await expect(presenceOnPage(first)).toContainText(text.list.presence.online)

  for (const page of [first, second, guest]) await page.goto(`/partida/${gameId}`)
  const results = (page: Page) => page.getByRole('dialog', { name: t.game.screen.over.stopped })
  await expect(results(guest).getByText(text.guest.results)).toBeVisible()
  await button(results(second), text.add.person(eva.name)).click()
  await expect(results(second).getByText(text.add.pending)).toBeVisible()
  await expect(button(results(second), text.add.person(marta.name))).toBeHidden()

  await button(results(first), t.end.rematch.action).click()
  await expect(first).toHaveURL(/\/sala\//)
  // The others are told, and land in the same room.
  await expect(results(guest).getByText(t.end.rematch.open)).toBeVisible()
  await button(results(guest), t.end.rematch.action).click()
  await results(second).getByRole('button', { name: t.game.screen.over.board }).click()
  await button(second, t.end.rematch.action).click()
  for (const page of [second, guest]) await expect(page).toHaveURL(new URL(first.url()).pathname)
  // In the room a guest reads what an account adds, and comes back with one.
  await expect(guest.getByText(text.guest.room)).toBeVisible()
  await expect(button(guest, text.invite.open)).toBeHidden()
  const upgrade = `/register?redirect=${encodeURIComponent(new URL(first.url()).pathname)}`
  await guest.getByRole('link', { name: t.account.guest.upgrade }).click()
  await expect(guest).toHaveURL(upgrade)
  for (const { name } of [ana, luis, marta]) {
    await expect(first.getByRole('listitem').filter({ hasText: name })).toBeVisible()
  }
  // Asking once more leads there too.
  const again = await api.post(`/rooms/${gameId}/rematch`, { headers: authHeaders(luis) })
  const { room_id } = (await again.json()) as { room_id: string }
  expect(new URL(first.url()).pathname).toBe(`/sala/${room_id}`)
  expect(room_id).not.toBe(gameId)
})

test('fits every screen, also with large text', async ({ api, loginAs }) => {
  const [luis, ana, eva] = await friends(api, 3)
  await inviteFriend(api, ana, luis, await createRoom(api, ana))
  await askFriend(api, await registerUser(api), luis)
  const page = await loginAs(luis)
  for (const path of ['/amigos', '/home']) {
    await page.goto(path)
    await expect(page.getByText(text.invitations.from(ana.name))).toBeVisible()
    const last = path === '/amigos' ? eva.name : t.home.games.empty.title
    await expect(page.getByText(last)).toBeVisible()
    for (const scale of ['100%', '200%']) {
      await page.evaluate(size => (document.documentElement.style.fontSize = size), scale)
      for (const [width, height] of [
        [360, 740],
        [844, 390],
        [768, 1024],
        [1440, 900],
      ]) {
        await page.setViewportSize({ width, height })
        // Nobody is pushed off the header, which does not scroll.
        await expect(profileLink(page, luis.name)).toBeInViewport({ ratio: 1 })
        const problems = await page.evaluate(() => {
          const wide = document.documentElement.scrollWidth - document.documentElement.clientWidth
          const small = [...document.querySelectorAll('button, main a, section a')].filter(
            element => {
              const { width, height } = element.getBoundingClientRect()
              return element.checkVisibility() && width > 0 && (width < 43.9 || height < 43.9)
            }
          )
          return {
            wide,
            small: small.map(element => element.outerHTML.slice(0, 200)),
          }
        })
        expect(problems, `${path} ${scale} ${width}`).toEqual({ wide: 0, small: [] })
      }
    }
  }
})
