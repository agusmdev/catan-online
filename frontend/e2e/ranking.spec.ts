/** The leaderboard and the match history. */
import { randomUUID } from 'node:crypto'
import {
  test,
  expect,
  authHeaders,
  createGuest,
  registerUser,
  type APIRequestContext,
  type Page,
  type TestUser,
} from './fixtures'
import { store } from './support/ranking'
import { t } from '../src/i18n/es'

const text = t.ranking
const { matches, standing } = text

async function idOf(api: APIRequestContext, user: TestUser): Promise<string> {
  const response = await api.get('/users/me', { headers: authHeaders(user) })
  return ((await response.json()) as { id: string }).id
}

const list = (page: Page) => page.getByRole('list', { name: text.title })
const games = (page: Page) =>
  page.getByRole('listitem').filter({ has: page.getByRole('list', { name: matches.players }) })

/** The page is not wider than the window, and every target is large enough for a finger. */
async function expectToFit(page: Page) {
  const problems = await page.evaluate(() => {
    const found: string[] = []
    if (document.documentElement.scrollWidth > window.innerWidth) found.push('scrolls-sideways')
    for (const target of document.querySelectorAll<HTMLElement>('main a, main button, nav a')) {
      // The link of a line covers the whole line.
      const area = target.closest('li') ?? target
      const { width, height } = area.getBoundingClientRect()
      if (target.checkVisibility() && (width < 43.5 || height < 43.5)) found.push(target.outerHTML)
    }
    return found
  })
  expect(problems).toEqual([])
}

// One leaderboard for everybody, so these take turns: first without anyone, then with 23 people.
test.describe('the leaderboard', () => {
  test.describe.configure({ mode: 'serial' })

  test('says that it is empty, and a guest reads how to get an account', async ({
    api,
    loginAs,
  }) => {
    const page = await loginAs(await createGuest(api))
    await page.goto('/home')
    await page.getByRole('navigation').getByRole('link', { name: text.title }).click()
    await expect(page).toHaveURL('/clasificacion')
    await expect(page.getByText(text.empty.title)).toBeVisible()
    await page.getByRole('main').getByRole('link', { name: text.guest.action }).click()
    await expect(page).toHaveURL('/register?redirect=%2Fclasificacion')
  })

  test('always has my own line, and grows with the keyboard alone', async ({
    api,
    user,
    authedPage: page,
  }) => {
    const rivals = await Promise.all(Array.from({ length: 22 }, () => registerUser(api)))
    const [me, ...ids] = await Promise.all([user, ...rivals].map(person => idOf(api, person)))
    store({
      ratings: [
        { user: me, rating: 912, games: 7 },
        ...ids.map((id, n) => ({ user: id, rating: 1500 - 20 * n, games: 30 })),
      ],
      games: [
        {
          kind: 'ranked',
          finished_at: '2026-03-05T15:00:00Z',
          seats: [
            { user: me, points: 10, place: 1, change: [892, 912] },
            { user: ids[0], points: 8, place: 2, change: [1510, 1500] },
            { user: ids[1], points: 5, place: 3, change: [1490, 1480] },
          ],
        },
      ],
    })
    await page.setViewportSize({ width: 360, height: 740 })
    await page.goto('/clasificacion')
    const lines = list(page).getByRole('listitem')
    // The first page, and mine after a gap.
    await expect(lines).toHaveCount(21)
    await expect(lines.first()).toContainText(rivals[0].name)
    await expect(lines.last()).toContainText(user.name)
    await expect(lines.last()).toContainText(text.place(23))
    await expect(lines.last()).toContainText(text.record(7, 1))
    const own = page.getByRole('complementary')
    await expect(own).toContainText('912')
    await expect(own).toContainText(text.change.up(20))
    await expectToFit(page)

    await page.getByRole('button', { name: text.more }).press('Enter')
    await expect(lines).toHaveCount(23)
    await expect(page.getByRole('button', { name: text.more })).toHaveCount(0)
    // The focus goes on where the list grew.
    await expect(page.getByRole('link', { name: rivals[20].name })).toBeFocused()
    await page.evaluate(() => (document.documentElement.style.fontSize = '200%'))
    await expectToFit(page)
    await page.keyboard.press('Enter')
    await expect(page).toHaveURL(`/jugador/${ids[20]}`)
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(matches.of(rivals[20].name))
  })
})

test('the history tells each game: day, table, result, points and rating', async ({
  api,
  user,
  authedPage: page,
}) => {
  const rival = await registerUser(api)
  const [me, other] = await Promise.all([idOf(api, user), idOf(api, rival)])
  store({
    ratings: [{ user: me, rating: 1007, games: 2 }],
    games: [
      {
        kind: 'ranked',
        finished_at: '2026-04-20T15:00:00Z',
        seats: [
          { user: me, points: 10, place: 1, outcome: 'replaced_by_bot', change: [1020, 1007] },
          { user: other, points: 7, place: 2, change: [1000, 1013] },
          { user: null, points: 4, place: 3 },
        ],
      },
      {
        kind: 'ranked',
        finished_at: '2026-04-12T15:00:00Z',
        seats: [
          { user: other, points: 9, place: 2, change: [1000, 1000] },
          { user: me, points: 11, place: 1, change: [1000, 1020] },
          { user: null, points: 3, place: 3 },
        ],
      },
      {
        kind: 'private',
        finished_at: '2026-02-20T15:00:00Z',
        seats: [
          { user: me, points: 6, place: 2 },
          { user: null, points: 10, place: 1 },
          { user: null, points: 5, place: 3 },
        ],
      },
    ],
  })
  await page.goto('/clasificacion')
  await page.getByRole('link', { name: standing.history }).click()
  await expect(page).toHaveURL(`/jugador/${me}`)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(matches.yours)
  const own = page.getByRole('complementary')
  await expect(own).toContainText(standing.needed(3))
  await expect(own).toContainText(text.change.down(13))

  await expect(page.getByRole('heading', { name: 'Abril de 2026' })).toBeVisible()
  const [lost, won, friendly] = [0, 1, 2].map(n => games(page).nth(n))
  // The seat came first, but a bot played it at the end.
  await expect(lost).toContainText(matches.replaced)
  await expect(lost).toContainText(text.change.down(13))
  await expect(won).toContainText('12 de abril')
  await expect(won).toContainText(matches.won.yours)
  await expect(won).toContainText(matches.kind.ranked)
  await expect(won).toContainText(text.change.up(20))
  await expect(won.getByRole('listitem').first()).toContainText(user.name)
  await expect(won.getByRole('listitem').first()).toContainText(matches.points(11))
  await expect(won.getByRole('listitem').nth(1)).toContainText(rival.name)
  await expect(friendly).toContainText(matches.kind.private)
  await expect(friendly).toContainText(matches.place(2))
  await expect(friendly).not.toContainText(text.rating)

  // Nobody else sees the private games.
  await page.goto(`/jugador/${other}`)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(matches.of(rival.name))
  await expect(games(page)).toHaveCount(2)
  const headers = authHeaders(user)
  const seen = await api.get(`/users/${other}/games?page=1`, { headers })
  expect(((await seen.json()) as { total: number }).total).toBe(2)
  // The same numbers as the server's.
  const rating = await api.get(`/ratings/${me}`, { headers })
  expect(await rating.json()).toMatchObject({ rating: 1007, games_played: 2 })
  const place = await api.get(`/ratings/${me}/place`, { headers })
  expect(await place.json()).toMatchObject({ entry: null, games_needed: 3 })
  const changes = await api.get(`/ratings/${me}/changes?size=1`, { headers })
  expect((await changes.json()).items[0]).toMatchObject({ before: 1020, after: 1007 })
  expect((await api.get('/ratings', { headers })).ok()).toBe(true)
})

test('a long history survives an outage and goes on where it was', async ({
  api,
  user,
  authedPage: page,
}) => {
  const me = await idOf(api, user)
  store({
    games: Array.from({ length: 21 }, (_, n) => ({
      kind: 'private',
      finished_at: `2026-02-${String(21 - n).padStart(2, '0')}T15:00:00Z`,
      seats: [
        { user: me, points: 6, place: 2 },
        { user: null, points: 10, place: 1 },
        { user: null, points: 5, place: 3 },
      ],
    })),
  })
  await page.goto(`/jugador/${me}`)
  await expect(games(page)).toHaveCount(20)
  await page.context().setOffline(true)
  await page.getByRole('button', { name: matches.more }).click()
  await expect(page.getByRole('alert')).toContainText(matches.moreFailed)
  await expect(games(page)).toHaveCount(20)
  await page.context().setOffline(false)
  await page.getByRole('button', { name: t.common.retry }).click()
  await expect(games(page)).toHaveCount(21)
  await expect(games(page).last()).toBeFocused()
})

test('a person with no games, and an address that leads to nobody', async ({
  authedPage: page,
  api,
  user,
}) => {
  await page.goto(`/jugador/${await idOf(api, user)}`)
  await expect(page.getByText(matches.empty.yours)).toBeVisible()
  await expect(page.getByText(standing.yoursNone)).toBeVisible()
  for (const nobody of [randomUUID(), 'nadie']) {
    await page.goto(`/jugador/${nobody}`)
    await expect(page.getByText(matches.notFound.title)).toBeVisible()
  }
  await page.getByRole('main').getByRole('link', { name: standing.leaderboard }).click()
  await expect(page).toHaveURL('/clasificacion')
})
