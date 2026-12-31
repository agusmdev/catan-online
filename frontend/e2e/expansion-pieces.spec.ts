/**
 * The pieces that an expansion puts on the board: chosen, tried and confirmed as a road is, on both
 * boards. The ship of Mareas stands for all of them. The real server and its engine play the game; the
 * cards and whose turn it is come from the database, because dice decide them.
 */
import { t } from '../src/i18n/es'
import type { BoardView } from '../src/types/board-view'
import {
  createGuest,
  expect,
  gamePage,
  registerUser,
  startGame,
  test,
  type APIRequestContext,
  type Locator,
  type Page,
  type TestUser,
} from './fixtures'
import { openBadLine, type BadLine } from './support/bad-line'
import { deal, giveCards, sql } from './support/game-state'
import { allHeard, listen } from './support/sound'

const text = t.placing
const ship = t.mareas.pieces.ship
const build = t.hand.buy.offerNamed(ship.confirm, ship.name)
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const trial = (page: Page) => gamePage(page).places.and(page.locator('[aria-pressed="true"]'))
/** The north tip of the first land in the first row. Both its edges lie at the sea. */
const COAST = 1

/**
 * The first of three people in their turn in a game of Mareas, with a settlement on the coast and
 * `cards` of each kind. No bots: they would be thinking about the state that this one replaces. Open it
 * at once: a game that nobody opens ends after EMPTY_GAME_SECONDS.
 */
async function atTheCoast(api: APIRequestContext, user: TestUser, cards: number) {
  const others = await Promise.all([createGuest(api), createGuest(api)])
  const game = await startGame(api, [user, ...others], 'variable', {
    expansion: { type: 'mareas', scenario: 'dos_orillas' },
  })
  deal(game, state => {
    const bought = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
    const turn = { number: 1, first: 0, active: 0, development_played: false, bought }
    state.phase = { type: 'main', turn, dice: [2, 3], trade: { offer: null, proposals: [] } }
    state.buildings[COAST] = { seat: 0, piece: 'settlement' }
    giveCards(state, 0, cards)
  })
  sql(`UPDATE games SET awaited_seats = '{0}' WHERE id = '${game}'`)
  return game
}

/** The panel is open by itself on a wide table, and in a sheet on any other. */
async function openPanel(page: Page) {
  // Not the "Construir" of a row in the panel. It waits while a piece is on its way.
  const bar = page.getByRole('group', { name: t.game.screen.actions.label })
  const opens = bar.getByRole('button', { name: t.game.screen.actions.build, exact: true })
  await expect(opens).toBeEnabled()
  if (!(await button(page, build).isVisible())) await opens.press('Enter')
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
      test.setTimeout(view === 'flat' ? 90_000 : 240_000)
      const user = await registerUser(api)
      const page = await loginAs(user)
      await page.emulateMedia({ reducedMotion: 'reduce' })
      const game = await atTheCoast(api, user, 3)
      await page.goto(`/partida/${game}`)
      const { board } = gamePage(page)
      if (view === 'low') {
        await expect(page.locator('canvas')).toBeVisible({ timeout: 60_000 })
        await expect(page.getByText(t.board.view.loading)).toHaveCount(0)
      }
      await listen(page)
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
      // Each of them had its sound, whatever the speakers of this browser made of it.
      const built = async () =>
        (await allHeard(page)).filter(({ sound }) => sound === 'ship-build').length
      await expect.poll(built).toBe(3)
      await openPanel(page)
      await expect(button(page, build)).toBeDisabled()
      await expect(page.getByText(t.hand.buy.leftOfIt(12), { exact: true })).toBeVisible()
    })
  })
}

test.describe('by a tap on the board', () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true })

  test('a refused ship leaves no trace, and the player chooses again', async ({ api, loginAs }) => {
    test.setTimeout(90_000)
    const user = await registerUser(api)
    const page = await loginAs(user)
    const game = await atTheCoast(api, user, 1)
    await page.goto(`/partida/${game}`)
    const { board, places, asks } = gamePage(page)
    const question = (trial: string) => page.locator('p[role=status]').filter({ hasText: trial })
    /** Nothing is marked when the finger comes down, and the edge at the coast reacts all the same. */
    const tapTheCoast = async () => {
      await openPanel(page)
      await button(page, build).click()
      const place = await middleOf(places.first())
      await button(page, text.cancel).click()
      await expect(places).toHaveCount(0)
      await middleOf(board)
      await page.touchscreen.tap(place.x, place.y)
      await expect(trial(page)).toHaveCount(1)
    }

    // A road may go there too, and the player can pay both: a tap alone means the road.
    await tapTheCoast()
    await expect(question(text.trial.road)).toBeVisible()
    // Without the brick for a road, it means the ship.
    deal(game, state => {
      const hand = state.players[0].resources
      state.supply.brick += hand.brick
      hand.brick = 0
    })
    await page.reload()
    await tapTheCoast()
    await expect(question(ship.trial)).toBeVisible()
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
