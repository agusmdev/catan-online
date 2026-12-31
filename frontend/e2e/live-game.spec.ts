/** People who play together through the screen, on the real server. */
import {
  test,
  expect,
  createRoom,
  joinRoom,
  errorToast,
  gamePage,
  isReady,
  playStep,
  registerUser,
  startGame,
  type Page,
  type TestUser,
} from './fixtures'
import { t } from '../src/i18n/es'
import type { APIRequestContext } from './fixtures'
import { openBadLine, type BadLine } from './support/bad-line'
import { deal, giveCards } from './support/game-state'

interface Table {
  gameId: string
  users: TestUser[]
  pages: Page[]
}

/** Three people at a table, each with a browser of their own. */
async function sitDown(
  api: APIRequestContext,
  loginAs: (user: TestUser) => Promise<Page>,
  board: 'fixed' | 'variable' = 'fixed'
): Promise<Table> {
  const users = [await registerUser(api), await registerUser(api), await registerUser(api)]
  const gameId = await startGame(api, users, board)
  const pages = await Promise.all(users.map(loginAs))
  await Promise.all(pages.map(page => page.goto(`/partida/${gameId}`)))
  for (const page of pages) await expect(gamePage(page).board).toBeVisible()
  return { gameId, users, pages }
}

/**
 * Plays until `done`, whoever has to act. A game is stuck when nobody can do anything for 30 s; how
 * long all of it may take is the time limit of the test.
 */
async function playUntil(pages: Page[], done: () => Promise<boolean>) {
  let last = Date.now()
  while (!(await done())) {
    // Together, as people do: the look at one page takes a second on a busy machine.
    const steps = await Promise.all(pages.map(page => playStep(page, done)))
    if (steps.some(Boolean)) last = Date.now()
    else if (Date.now() - last > 30_000) throw new Error('nobody could do anything for 30 s')
  }
}

const isYourTurn = async (page: Page) => {
  const { turn, roll, end } = gamePage(page)
  return (await turn.isVisible()) && ((await roll.isVisible()) || (await end.isVisible()))
}
/** The page whose player has the turn, once somebody has it. */
async function active(pages: Page[]): Promise<Page> {
  let found: Page | undefined
  await expect(async () => {
    for (const page of pages) if (await isYourTurn(page)) found = page
    expect(found).toBeDefined()
  }).toPass()
  return found as Page
}
const hasRolled = (page: Page) => isReady(gamePage(page).end)

test('three people roll for the first turn and play several turns', async ({ api, loginAs }) => {
  test.setTimeout(120_000)
  const { pages } = await sitDown(api, loginAs)
  await playUntil(pages, async () => {
    for (const page of pages) if (await isYourTurn(page)) return true
    return false
  })
  const seen = new Set<Page>()
  await playUntil(pages, async () => {
    for (const page of pages) if (await isYourTurn(page)) seen.add(page)
    return seen.size === pages.length
  })
})

test('people place their first pieces, and everyone sees them', async ({ api, loginAs }) => {
  test.setTimeout(120_000)
  const { pages } = await sitDown(api, loginAs, 'variable')
  // Everyone has two settlements and two roads when the first turn begins.
  await playUntil(pages, async () => {
    for (const page of pages)
      if (await isReady(gamePage(page).roll)) {
        if (await isYourTurn(page)) return true
      }
    return false
  })
  for (const page of pages) {
    const pieces = gamePage(page).board.getByRole('listitem')
    await expect(pieces.filter({ hasText: /^Poblado/ })).toHaveCount(6)
  }
})

test('a reload in the middle of a turn changes nothing', async ({ api, loginAs }) => {
  test.setTimeout(120_000)
  const { pages } = await sitDown(api, loginAs)
  await playUntil(pages, async () => (await Promise.all(pages.map(hasRolled))).some(Boolean))
  const page = await active(pages)
  const before = await gamePage(page).hand.innerText()
  await page.reload()
  await expect(gamePage(page).end).toBeEnabled()
  expect(await gamePage(page).hand.innerText()).toBe(before)
})

test('a lost connection comes back to the game as it is by then', async ({ api, loginAs }) => {
  test.setTimeout(120_000)
  const { pages } = await sitDown(api, loginAs)
  await playUntil(pages, async () => (await Promise.all(pages.map(hasRolled))).some(Boolean))
  const page = await active(pages)
  const [away, ...others] = pages.filter(other => other !== page)
  await away.context().setOffline(true)
  await expect(gamePage(away).lost).toBeVisible({ timeout: 25_000 })
  // The eye has the note over the board, and a screen reader hears it, once.
  const aloud = away.getByTestId('aloud')
  await expect(aloud.getByText(t.connection.note.reconnecting)).toHaveCount(1)
  await expect(gamePage(away).board).toBeVisible()

  await gamePage(page).end.click()
  await expect(gamePage(page).end).toBeHidden()
  await away.context().setOffline(false)
  await expect(gamePage(away).lost).toBeHidden({ timeout: 20_000 })
  // And hears that it is back: the old news does not stay.
  await expect(aloud.getByText(t.aloud.online)).toHaveCount(1)
  await expect(aloud.getByText(t.connection.note.reconnecting)).toHaveCount(0)
  await expect(async () => {
    const turns = await Promise.all([away, ...others].map(isYourTurn))
    expect(turns.filter(Boolean)).toHaveLength(1)
  }).toPass()
})

test('only the newest tab plays, and the old one can take it back', async ({ api, loginAs }) => {
  test.setTimeout(120_000)
  const { pages, gameId } = await sitDown(api, loginAs)
  const [first] = pages
  const second = await first.context().newPage()
  await second.goto(`/partida/${gameId}`)
  await expect(gamePage(second).board).toBeVisible()
  await expect(first.getByText(t.connection.replaced.title)).toBeVisible()
  await first.getByRole('button', { name: t.connection.replaced.action }).click()
  await expect(gamePage(first).board).toBeVisible()
  await expect(second.getByText(t.connection.replaced.title)).toBeVisible()
})

test('signing out in another tab leaves the game', async ({ api, loginAs }) => {
  test.setTimeout(120_000)
  const { pages, gameId } = await sitDown(api, loginAs)
  const home = await pages[0].context().newPage()
  await home.goto('/perfil')
  await home.getByRole('button', { name: t.auth.signOut }).click()
  await expect(pages[0]).toHaveURL(`/login?redirect=${encodeURIComponent(`/partida/${gameId}`)}`)
})

test('a move counts once when the line drops right after it (WS-MOVE-4)', async ({
  api,
  loginAs,
}) => {
  test.setTimeout(120_000)
  const { pages } = await sitDown(api, loginAs)
  await playUntil(pages, async () => (await Promise.all(pages.map(hasRolled))).some(Boolean))
  const page = await active(pages)
  const others = pages.filter(other => other !== page)
  const before = await gamePage(others[0]).turn.innerText()
  await gamePage(page).end.click()
  await page.context().setOffline(true)
  await page.context().setOffline(false)

  // Exactly one turn later for everybody, however often the move was sent.
  const next = before.replace(/\d+/, number => String(Number(number) + 1))
  for (const player of pages) await expect(gamePage(player).turn).toHaveText(next)
  await expect(errorToast(page)).toHaveCount(0)
  await playUntil(pages, async () => (await Promise.all(pages.map(hasRolled))).some(Boolean))
  for (const player of pages) await expect(gamePage(player).turn).toHaveText(next)
})

test('a room shows who is there, though its version stays the same (WS-ROOM-2)', async ({
  api,
  loginAs,
}) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const { room_id, code } = await createRoom(api, ana)
  await joinRoom(api, luis, code)
  const [host, friend] = [await loginAs(ana), await loginAs(luis)]
  for (const page of [host, friend]) await page.goto(`/sala/${room_id}`)
  const row = host.getByRole('listitem').filter({ hasText: luis.name })
  await expect(row).toBeVisible()
  await expect(row.getByText(t.room.seats.offline)).toBeHidden()
  await friend.close()
  await expect(row.getByText(t.room.seats.offline)).toBeVisible()
  const back = await loginAs(luis)
  await back.goto(`/sala/${room_id}`)
  await expect(row.getByText(t.room.seats.offline)).toBeHidden()
})

const overSlowLine = test.extend<{ line: BadLine }>({
  line: async ({ boardView: _view }, use) => {
    const line = await openBadLine()
    await use(line)
    await line.close()
  },
  proxy: async ({ line }, use) => {
    await use({ server: line.address })
  },
})

overSlowLine.describe('the first press after the page opens', () => {
  overSlowLine.use({ viewport: { width: 390, height: 844 }, hasTouch: true })

  const bought = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
  const turn = { number: 1, first: 0, active: 0, development_played: false, bought }
  const variants = { chronicles: false, gentle_robber: false, harbour_guild: false }
  // The buttons of the bar, also one that an expansion brings: with the rules come more changes then.
  for (const { name, expansion, title } of [
    { name: t.game.screen.actions.build, expansion: null, title: t.hand.buy.title },
    {
      name: t.caravanas.act.open.workshops,
      expansion: { type: 'caravanas', scenario: 'workshops', variants },
      title: t.caravanas.act.titles.workshops,
    },
  ] as const) {
    overSlowLine(`"${name}" counts while the rules arrive`, async ({ api, loginAs, line }) => {
      const users = await Promise.all([registerUser(api), registerUser(api), registerUser(api)])
      const game = await startGame(api, users, 'variable', { expansion })
      deal(game, state => {
        const trade = { offer: null, proposals: [] }
        state.phase = { type: 'main', turn, dice: [2, 3], trade }
        state.buildings[state.buildings.indexOf(null)] = { seat: 0, piece: 'settlement' }
        giveCards(state, 0, 5)
      })
      line.hold(/\/engine-[^/]*\.wasm$/)
      const page = await loginAs(users[0])
      await page.goto(`/partida/${game}`)
      const bar = page.getByRole('group', { name: t.game.screen.actions.label })
      const opens = bar.getByRole('button', { name, exact: true })
      const end = bar.getByRole('button', { name: t.status.turn.end, exact: true })
      await expect(opens).toBeEnabled()
      await expect(end).toBeDisabled()
      // It shrinks a little under the finger, but it stays where it is.
      const middle = async () => {
        const box = await opens.boundingBox()
        return box && [box.x + box.width / 2, box.y + box.height / 2].map(Math.round)
      }
      const before = await middle()

      // The finger goes down before the rules are here, and up when they are.
      await opens.hover()
      await page.mouse.down()
      line.release()
      await expect(end).toBeEnabled()
      expect(await middle()).toEqual(before)
      await page.mouse.up()
      await expect(page.getByRole('dialog', { name: title })).toBeVisible()
    })
  }
})
