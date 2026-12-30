/**
 * Placing pieces in the real game page: people in browsers of their own, the real server and its
 * engine. Rooms and moves go through the app and the API. Only the cards of a hand and the first
 * roll come from the database: dice decide them, so no request can ask for them.
 *
 * Two tests, and not one after the other: the beginners' board has everybody's first pieces, so
 * what comes after a setup does not have to play one, and needs only who builds and who watches.
 */
import { t } from '../src/i18n/es'
import {
  createGuest,
  expect,
  gamePage,
  startGame,
  test,
  type APIRequestContext,
  type Locator,
  type Page,
} from './fixtures'
import { deal, draw, giveCards } from './support/game-state'

const text = t.placing
const screen = t.game.screen
const board = (page: Page) => page.getByRole('region', { name: t.board.label })
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const places = (page: Page) => board(page).getByRole('group', { name: /^Lugares/ })
const offered = (page: Page) => places(page).getByRole('button')
const trial = (page: Page) => places(page).locator('[aria-pressed="true"]')
/** What the bar over the board asks for. What is said aloud can have the same words. */
const asks = (page: Page, words: string) => gamePage(page).asks(words)
/** Pieces of every colour that stand on the board, not trials. */
const standing = (page: Page, piece: string) =>
  board(page).locator(
    `[data-piece] [data-sprite^="pieces/${piece}-"]:not([data-sprite$="-shadow"])`
  )

/** Points at a place once the board is still. */
async function point(page: Page, place: Locator) {
  let last = { x: 0, y: 0 }
  await expect(async () => {
    const box = await place.boundingBox()
    if (!box) throw new Error('not on screen')
    const now = { x: box.x + box.width / 2, y: box.y + box.height / 2 }
    const moved = Math.hypot(now.x - last.x, now.y - last.y)
    last = now
    expect(moved).toBeLessThan(0.5)
  }).toPass({ intervals: [120] })
  await page.mouse.click(last.x, last.y)
  await expect(trial(page)).toHaveCount(1)
}

/** The seat of the person for whom the game waits: the one whose page shows this. */
async function whoSees(pages: Page[], sign: (page: Page) => Locator): Promise<number> {
  let found = -1
  await expect(async () => {
    const seen = await Promise.all(pages.map(page => sign(page).isVisible()))
    found = seen.indexOf(true)
    expect(found).toBeGreaterThanOrEqual(0)
  }).toPass({ intervals: [100] })
  return found
}

const PHONE = { width: 360, height: 740 }
const TABLET = { width: 768, height: 1024 }
const DESKTOP = { width: 1440, height: 900 }

/** Three guests, who need no password, in a game of their own. */
async function newGame(api: APIRequestContext, kind: 'fixed' | 'variable') {
  const users = await Promise.all([createGuest(api), createGuest(api), createGuest(api)])
  return { users, game: await startGame(api, users, kind) }
}

test('three browsers: the whole setup', async ({ api, loginAs }) => {
  test.setTimeout(90_000)
  const { users, game } = await newGame(api, 'variable')
  const pages = await Promise.all(
    [PHONE, TABLET, DESKTOP].map(async (size, seat) => {
      const page = await loginAs(users[seat])
      await page.setViewportSize(size)
      await page.goto(`/partida/${game}`)
      await expect(board(page)).toBeVisible()
      return page
    })
  )

  // Everyone rolls for the first turn, again after a tie.
  const setup = (page: Page, round: 1 | 2) => asks(page, text.ask.setupSettlement(round))
  await expect(async () => {
    for (const page of pages) {
      const roll = button(page, t.status.turn.roll)
      if ((await roll.isVisible()) && (await roll.isEnabled())) await roll.click()
    }
    const asked = await Promise.all(pages.map(page => setup(page, 1).isVisible()))
    expect(asked).toContain(true)
  }).toPass({ intervals: [200], timeout: 30_000 })

  for (let turn = 0; turn < 6; turn++) {
    const page = pages[await whoSees(pages, shown => setup(shown, turn < 3 ? 1 : 2))]
    await point(page, offered(page).nth(5 * turn + 4))
    await button(page, text.confirmHere.settlement).click()
    await expect(asks(page, text.ask.setupRoad)).toBeVisible()
    await point(page, offered(page).first())
    await button(page, text.confirmHere.road).click()
    // Everyone sees both pieces.
    for (const viewer of pages) {
      await expect(standing(viewer, 'settlement')).toHaveCount(turn + 1)
      await expect(standing(viewer, 'road')).toHaveCount(turn + 1)
    }
  }
  // Then the first turn begins, for one of them.
  await whoSees(pages, shown =>
    shown.getByRole('button', { name: t.status.turn.roll, exact: true, disabled: false })
  )
})

test('two browsers: everything that can be built after the setup', async ({ api, loginAs }) => {
  test.setTimeout(90_000)
  const { users, game } = await newGame(api, 'fixed')
  // The first turn, after dice without a 7, with the cards that dice may not bring.
  const seat = 0
  deal(game, state => {
    if (state.phase.type !== 'first_player') throw new Error('not before the first turn')
    const none = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
    const turn = { number: 1, first: seat, active: seat, development_played: false, bought: none }
    state.phase = { type: 'main', turn, dice: [2, 3], trade: { offer: null, proposals: [] } }
    giveCards(state, seat, 4)
    draw(state, 'road_building', 1)
    state.players[seat].development.road_building += 1
  })
  const [page, other] = await Promise.all(
    [PHONE, TABLET].map(async (size, index) => {
      const shown = await loginAs(users[index])
      await shown.setViewportSize(size)
      await shown.goto(`/partida/${game}`)
      await expect(standing(shown, 'settlement')).toHaveCount(6)
      return shown
    })
  )

  // From 1280 px the shop is always there; on a smaller screen it is in a sheet.
  const openShop = async () => {
    const shop = button(page, screen.actions.build)
    if (await shop.isVisible()) await shop.click()
  }
  const choose = async (piece: 'road' | 'settlement' | 'city') => {
    await openShop()
    await button(page, t.hand.buy.actionNamed(piece)).click()
    await expect(asks(page, text.ask[piece])).toBeVisible()
  }

  // A trial taken back leaves nothing, here or for the others.
  await choose('road')
  await point(page, offered(page).first())
  await button(page, text.cancel).click()
  await expect(places(page)).toHaveCount(0)
  await expect(standing(other, 'road')).toHaveCount(6)

  await choose('road')
  await point(page, offered(page).first())
  await button(page, text.confirmHere.road).click()
  await expect(standing(other, 'road')).toHaveCount(7)

  await choose('city')
  await point(page, offered(page).first())
  await button(page, text.confirmHere.city).click()
  await expect(standing(other, 'city')).toHaveCount(1)
  await expect(standing(other, 'settlement')).toHaveCount(5)

  // Both free roads.
  const cards = button(page, screen.actions.cards(1))
  if (await cards.isVisible()) await cards.click()
  const play = t.hand.development.playNamed('road_building')
  await button(page, play).click()
  await page
    .getByRole('dialog', { name: t.hand.play.title('road_building') })
    .getByRole('button', { name: play })
    .click()
  for (const left of [2, 1]) {
    await expect(asks(page, text.ask.freeRoads(left))).toBeVisible()
    await point(page, offered(page).last())
    await button(page, text.confirmHere.road).click()
    await expect(standing(other, 'road')).toHaveCount(10 - left)
  }

  // Three more roads nearly always reach a free corner. If not, one more does.
  await openShop()
  const settle = button(page, t.hand.buy.actionNamed('settlement'))
  await expect(settle).toBeVisible()
  if (await settle.isDisabled()) {
    await button(page, t.hand.buy.actionNamed('road')).click()
    await point(page, offered(page).first())
    await button(page, text.confirmHere.road).click()
    await expect(standing(other, 'road')).toHaveCount(10)
    await openShop()
  }
  await settle.click()
  await point(page, offered(page).first())
  await button(page, text.confirmHere.settlement).click()
  await expect(standing(other, 'settlement')).toHaveCount(6)

  // The server refuses: the cards are gone, and this screen does not know it yet.
  const roads = await standing(page, 'road').count()
  await choose('road')
  await point(page, offered(page).first())
  deal(game, state => giveCards(state, seat, 0))
  await button(page, text.confirmHere.road).click()
  await expect(page.getByText(screen.failed.why.not_enough_cards)).toBeVisible()
  await expect(trial(page)).toHaveCount(0)
  await expect(board(page).locator('[data-pending]')).toHaveCount(0)
  await expect(standing(page, 'road')).toHaveCount(roads)
})
