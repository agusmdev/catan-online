/**
 * The pieces that an expansion puts on the board: chosen, tried and confirmed as a road is, on both
 * boards. The ship of Mareas stands for all of them. The real server and its engine play the game; the
 * cards and whose turn it is come from the database, because dice decide them.
 */
import { t } from '../src/i18n/es'
import type { BoardView } from '../src/types/board-view'
import {
  authHeaders,
  createRoom,
  expect,
  gamePage,
  registerUser,
  test,
  type APIRequestContext,
  type Locator,
  type Page,
  type TestUser,
} from './fixtures'
import { openBadLine, type BadLine } from './support/bad-line'
import { deal, giveCards } from './support/game-state'

const text = t.placing
const ship = t.mareas.ship
const build = t.hand.buy.offerNamed(ship.confirm, ship.name)
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const trial = (page: Page) => gamePage(page).places.and(page.locator('[aria-pressed="true"]'))
/** The north tip of the first land in the first row. Both its edges lie at the sea. */
const COAST = 1

/** Seat 0 in its turn in a game of Mareas, with a settlement on the coast and `cards` of each kind. */
async function atTheCoast(api: APIRequestContext, user: TestUser, cards: number) {
  const headers = authHeaders(user)
  const { room_id } = await createRoom(api, user, {
    expansion: { type: 'mareas', scenario: 'dos_orillas' },
    turn_seconds: null,
    bots: 'easy',
  })
  for (const seat of [1, 2, 3])
    await api.put(`/rooms/${room_id}/seats/${seat}/bot`, { headers, data: {} })
  const started = await api.post(`/rooms/${room_id}/start`, { headers })
  const { game_id } = (await started.json()) as { game_id: string }
  deal(game_id, state => {
    const bought = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
    const turn = { number: 1, first: 0, active: 0, development_played: false, bought }
    state.phase = { type: 'main', turn, dice: [2, 3], trade: { offer: null, proposals: [] } }
    state.buildings[COAST] = { seat: 0, piece: 'settlement' }
    giveCards(state, 0, cards)
  })
  return game_id
}

/** The panel is open by itself on a wide table, and in a sheet on any other. */
async function openPanel(page: Page) {
  const open = button(page, t.game.screen.actions.build)
  await expect(open).toBeEnabled()
  if (!(await button(page, build).isVisible())) await open.press('Enter')
  await expect(button(page, build)).toBeVisible()
}

/** The middle of an element once it has stopped moving. */
async function middleOf(element: Locator) {
  let last = { x: 0, y: 0 }
  await expect(async () => {
    const box = await element.boundingBox()
    if (!box) throw new Error('not on screen')
    const now = { x: box.x + box.width / 2, y: box.y + box.height / 2 }
    const moved = Math.hypot(now.x - last.x, now.y - last.y)
    last = now
    expect(moved).toBeLessThan(0.5)
  }).toPass({ intervals: [150], timeout: 20_000 })
  return last
}

const paid = (page: Page, left: number) =>
  expect(gamePage(page).hand.getByText(t.hand.held('wool', left), { exact: true })).toBeAttached()

async function buildWith(page: Page, way: 'mouse' | 'touch') {
  const { places, asks } = gamePage(page)
  const press = async (target: Locator) => {
    const { x, y } = await middleOf(target)
    // A little beside it: the board finds the nearest place.
    if (way === 'touch') await page.touchscreen.tap(x + 4, y + 4)
    else await page.mouse.click(x + 4, y + 4)
  }
  await openPanel(page)
  await button(page, build).click()
  await expect(asks(ship.ask)).toBeVisible()
  await expect(page.getByRole('group', { name: text.cost, exact: true })).toBeVisible()
  await press(places.first())
  await expect(trial(page)).toHaveCount(1)
  // The question, and the name of the place for who cannot see it.
  const name = await trial(page).getAttribute('aria-label')
  expect(name).toContain(t.board.hex('sea'))
  await expect(page.locator('p[role=status]').filter({ hasText: ship.trial })).toContainText(
    name ?? ''
  )
  await button(page, text.here(ship.confirm)).click()
}

async function buildWithKeys(page: Page) {
  const { places } = gamePage(page)
  const focused = places.and(page.locator(':focus'))
  await openPanel(page)
  await button(page, build).press('Enter')
  // The focus is on a place already. Escape leaves, also with one on trial.
  await expect(focused).toHaveCount(1)
  // Each place says what lies around it, also out at sea where it touches no land.
  const names = await places.evaluateAll(all => all.map(place => place.getAttribute('aria-label')))
  for (const name of names) expect(name).toMatch(/ (entre|al \S+ de) \S/)
  await page.keyboard.press('Enter')
  await expect(trial(page)).toHaveCount(1)
  await page.keyboard.press('Escape')
  await expect(places).toHaveCount(0)

  await openPanel(page)
  await button(page, build).press('Enter')
  await expect(focused).toHaveCount(1)
  const first = await focused.getAttribute('data-target')
  await page.keyboard.press('ArrowRight')
  await expect(focused).not.toHaveAttribute('data-target', first ?? '')
  await page.keyboard.press('Enter')
  await expect(trial(page)).toHaveCount(1)
  await page.keyboard.press('Enter')
}

const FORMS = [
  { view: 'flat', width: 390, height: 844 },
  { view: 'flat', width: 1440, height: 900 },
  { view: 'low', width: 390, height: 844 },
  { view: 'low', width: 1280, height: 720 },
] as const satisfies { view: BoardView; width: number; height: number }[]

for (const { view, width, height } of FORMS) {
  test.describe(`on the ${view} board at ${width} px`, () => {
    test.use({ boardView: view, viewport: { width, height }, hasTouch: true })

    test('a ship by mouse, one by touch and one with the keyboard', async ({ api, loginAs }) => {
      test.setTimeout(view === 'flat' ? 60_000 : 170_000)
      const user = await registerUser(api)
      const game = await atTheCoast(api, user, 3)
      const page = await loginAs(user)
      await page.emulateMedia({ reducedMotion: 'reduce' })
      await page.goto(`/partida/${game}`)
      const { board } = gamePage(page)
      if (view === 'low') {
        await expect(page.locator('canvas')).toBeVisible({ timeout: 60_000 })
        await expect(page.getByText(t.board.view.loading)).toHaveCount(0)
      }
      await paid(page, 3)
      await buildWith(page, 'mouse')
      await paid(page, 2)
      await buildWith(page, 'touch')
      await paid(page, 1)
      await buildWithKeys(page)
      await paid(page, 0)

      // The board has all three, nothing is left on trial, and there are no cards for one more.
      await expect(gamePage(page).places).toHaveCount(0)
      if (view === 'flat') await expect(board.locator('[data-piece^="ship-"]')).toHaveCount(3)
      else await expect(board).toHaveAttribute('data-view', 'low')
      await openPanel(page)
      await expect(button(page, build)).toBeDisabled()
      await expect(page.getByText(t.hand.buy.leftOfIt(12), { exact: true })).toBeVisible()
    })
  })
}

test.describe('by a tap on the board', () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true })

  test('a refused ship leaves no trace, and the player chooses again', async ({ api, loginAs }) => {
    const user = await registerUser(api)
    const game = await atTheCoast(api, user, 1)
    const page = await loginAs(user)
    await page.goto(`/partida/${game}`)
    const { board, places, asks } = gamePage(page)
    await openPanel(page)
    await button(page, build).click()
    const place = await middleOf(places.first())
    await button(page, text.cancel).click()
    await expect(places).toHaveCount(0)

    // Nothing is marked, and the sea edges react all the same.
    await middleOf(board)
    await page.touchscreen.tap(place.x, place.y)
    await expect(trial(page)).toHaveCount(1)
    // The cards are gone, and this screen does not know it yet.
    deal(game, state => giveCards(state, 0, 0))
    await button(page, text.here(ship.confirm)).click()
    await expect(page.getByText(t.game.screen.failed.why.not_enough_cards)).toBeVisible()
    await expect(trial(page)).toHaveCount(0)
    await expect(board.locator('[data-pending]')).toHaveCount(0)
    await expect(board.locator('[data-piece^="ship-"]')).toHaveCount(0)
    await expect(asks(ship.ask)).toBeVisible()
  })
})

const overBadLine = test.extend<{ line: BadLine }>({
  line: async ({ boardView: _view }, use) => {
    const line = await openBadLine()
    await use(line)
    await line.close()
  },
  proxy: async ({ line }, use) => {
    await use({ server: line.address })
  },
})

overBadLine.describe('over a line that breaks off', () => {
  overBadLine.use({ boardView: 'low', viewport: { width: 400, height: 560 } })

  overBadLine('without its pieces in 3D the game goes on, flat', async ({ api, loginAs, line }) => {
    overBadLine.setTimeout(75_000)
    line.breakOff(/Scene3D/)
    const user = await registerUser(api)
    const page = await loginAs(user)
    await page.goto(`/partida/${await atTheCoast(api, user, 1)}`)
    await expect(page.getByText(t.board.view.missingHint)).toBeVisible({ timeout: 40_000 })
    expect(line.asked.some(path => path.includes('Scene3D'))).toBe(true)
    await expect(page.locator('canvas')).toHaveCount(0)
    await openPanel(page)
    await button(page, build).press('Enter')
    await expect(gamePage(page).places.first()).toBeVisible()
  })
})
