/** The page of a finished game and its replay, with a whole game that the real engine played. */
import {
  test,
  expect,
  authHeaders,
  createGuest,
  gamePage,
  registerUser,
  startGame,
  storeFinishedGame,
  type APIRequestContext,
  type Page,
  type TestUser,
} from './fixtures'
import { t } from '../src/i18n/es'
import { deal, draw, giveCards } from './support/game-state'
import type { GameStatistics, ReplayPage } from '../src/types/finished-game'

const text = t.end

async function read<T>(api: APIRequestContext, user: TestUser, path: string): Promise<T> {
  const response = await api.get(path, { headers: authHeaders(user) })
  expect(response.ok(), await response.text()).toBe(true)
  return (await response.json()) as T
}

const noSidewaysScroll = (page: Page) =>
  expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth))
    .toBeLessThanOrEqual(0)

test('from the end of a game to its numbers, and to a turn of the replay', async ({
  api,
  loginAs,
}) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const gameId = await storeFinishedGame(api, [ana, luis, null, null])
  const statistics = await read<GameStatistics>(api, ana, `/games/${gameId}/statistics`)
  const page = await loginAs(ana)

  await page.goto(`/partida/${gameId}`)
  await page.getByRole('link', { name: text.open }).click()
  await expect(page).toHaveURL(`/partida/${gameId}/resumen`)

  // The numbers on screen are those of the server.
  const winner = statistics.game.winner_seat
  const title = winner === 0 ? text.summary.youWon : / ganó la partida$/
  await expect(page.getByRole('heading', { level: 1, name: title })).toBeVisible()
  for (const { points } of statistics.seats) {
    await expect(page.getByText(text.standings.sources(points)).first()).toBeVisible()
  }
  const seven = statistics.dice.find(({ total }) => total === 7)?.count ?? 0
  await expect(page.getByText(new RegExp(`^7: salió ${seven} ve`))).toHaveCount(1)
  const stolen = page.getByRole('row').filter({ hasText: text.moved.stolen })
  await expect(stolen.getByRole('cell')).toHaveText(
    statistics.seats.map(seat => String(seat.stolen))
  )

  // The chart is a slider: a screen reader hears the points of the turn.
  const slider = page.getByRole('slider', { name: text.progress.slider })
  await slider.press('Home')
  await expect(slider).toHaveAttribute('aria-valuetext', new RegExp(`^${text.progress.start}: `))
  for (let turn = 0; turn < 12; turn++) await slider.press('ArrowRight')
  await expect(slider).toHaveAttribute('aria-valuetext', /^Turno 12: /)
  await page.getByRole('link', { name: text.progress.replayFromTurn('Turno 12') }).click()

  await expect(page).toHaveURL(`/partida/${gameId}/repeticion?turno=12`)
  await expect(gamePage(page).board).toBeVisible()
  await expect(page.getByRole('combobox', { name: text.replay.turn })).toHaveValue('12')
  await page.getByRole('link', { name: text.replay.back }).click()
  await expect(page).toHaveURL(`/partida/${gameId}/resumen`)
})

test('the replay plays, steps and jumps, with buttons and keys', async ({ api, loginAs }) => {
  const ana = await createGuest(api)
  const gameId = await storeFinishedGame(api, [ana, null, null, null])
  const { last_seq: last, steps } = await read<ReplayPage>(api, ana, `/games/${gameId}/replay`)
  const page = await loginAs(ana)
  await page.goto(`/partida/${gameId}/repeticion`)
  const controls = page.getByRole('region', { name: text.replay.controls })
  const at = (seq: number) => expect(controls.getByText(text.replay.move(seq, last))).toBeVisible()
  const press = (name: string) => controls.getByRole('button', { name, exact: true }).click()
  const pieces = gamePage(page)
    .board.getByRole('listitem')
    .filter({ hasText: /^Poblado/ })

  await at(0)
  await expect(pieces).toHaveCount(0)
  await press(text.replay.nextMove)
  await at(1)
  await page.keyboard.press('ArrowRight')
  await at(2)
  await page.keyboard.press('ArrowLeft')
  await at(1)

  // The board shows the position of the step.
  const first = steps.findIndex(({ events }) => events.some(e => e.type === 'settlement_built'))
  for (let seq = 1; seq < first; seq++) await page.keyboard.press('ArrowRight')
  await at(first)
  await expect(pieces).toHaveCount(1)

  // By turns: a second step back leaves the turn.
  const turn = controls.getByRole('combobox', { name: text.replay.turn })
  await turn.selectOption('5')
  await controls.getByRole('button', { name: text.replay.nextTurn }).click()
  await expect(turn).toHaveValue('6')
  await page.keyboard.press('ArrowRight')
  await page.keyboard.press('PageUp')
  await expect(turn).toHaveValue('6')
  await page.keyboard.press('PageUp')
  await expect(turn).toHaveValue('5')

  // Playing goes on by itself until a pause, and to the end.
  await page.keyboard.press('Home')
  await press(text.replay.speed(1))
  await expect(controls.getByRole('button', { name: text.replay.speed(2) })).toBeVisible()
  await press(text.replay.play)
  await at(3)
  await page.keyboard.press('Home')
  await expect(controls.getByRole('button', { name: text.replay.play })).toBeVisible()
  await at(0)
  await page.keyboard.press('End')
  await at(last)
  await expect(controls.getByRole('button', { name: text.replay.again })).toBeVisible()

  // Her own cards, and nobody else's.
  await expect(gamePage(page).hand).toBeVisible()
})

test('a game that cannot be shown says why', async ({ api, loginAs }) => {
  const [ana, stranger] = [await createGuest(api), await createGuest(api)]
  const old = await storeFinishedGame(api, [ana, null, null], { rulesVersion: 999 })
  const page = await loginAs(ana)
  for (const path of ['resumen', 'repeticion']) {
    await page.goto(`/partida/${old}/${path}`)
    await expect(page.getByText(text.problem.replay_not_available.title)).toBeVisible()
  }
  const other = await loginAs(stranger)
  await other.goto(`/partida/${old}/resumen`)
  await expect(other.getByText(text.problem.not_found.title)).toBeVisible()
})

test('both pages fit a phone, upright and on its side, with text at 200 %', async ({
  api,
  loginAs,
}) => {
  const ana = await createGuest(api)
  const gameId = await storeFinishedGame(api, [ana, null, null, null])
  const page = await loginAs(ana)
  for (const path of ['resumen', 'repeticion?turno=20']) {
    await page.setViewportSize({ width: 360, height: 740 })
    await page.goto(`/partida/${gameId}/${path}`)
    await expect(page.getByRole('slider')).toBeVisible()
    for (const size of ['100%', '200%']) {
      await page.evaluate(value => (document.documentElement.style.fontSize = value), size)
      for (const [width, height] of [
        [360, 740],
        [844, 390],
      ]) {
        await page.setViewportSize({ width, height })
        await noSidewaysScroll(page)
        if (path.startsWith('repeticion')) {
          await expect(page.getByRole('button', { name: text.replay.play })).toBeInViewport()
        }
      }
    }
  }
})

test('on a phone the results leave the board behind them, and no open shop', async ({
  api,
  loginAs,
}) => {
  test.setTimeout(90_000)
  const people = [await registerUser(api), await createGuest(api), await createGuest(api)]
  const game = await startGame(api, people)
  // The first player has 9 points, and the next card of the deck is one more.
  deal(game, state => {
    const bought = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
    const turn = { number: 1, first: 0, active: 0, development_played: false, bought }
    state.phase = { type: 'main', turn, dice: [2, 3], trade: { offer: null, proposals: [] } }
    for (const building of state.buildings) if (building?.seat === 0) building.piece = 'city'
    draw(state, 'knight', 3)
    state.players[0].played.knight = 3
    state.largest_army = 0
    draw(state, 'victory_point', 4)
    state.players[0].development.victory_point = 3
    state.deck.unshift('victory_point')
    giveCards(state, 0, 1)
  })
  const [winner, rival] = [await loginAs(people[0]), await loginAs(people[1])]
  const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
  for (const page of [winner, rival]) {
    await page.setViewportSize({ width: 360, height: 740 })
    await page.goto(`/partida/${game}`)
    const shop = page.getByRole('dialog', { name: t.hand.buy.title })
    // The bar takes no press just after its buttons changed, and they do when the page is ready.
    await expect(async () => {
      if (!(await shop.isVisible())) await button(page, t.game.screen.actions.build).click()
      await expect(shop).toBeVisible({ timeout: 2000 })
    }).toPass()
  }
  await button(winner, t.hand.buy.actionNamed('development')).click()
  await button(winner, t.hand.buy.action.development).click()

  const { over } = t.game.screen
  for (const [page, title] of [
    [winner, over.youWon],
    [rival, over.won(people[0].name)],
  ] as const) {
    const results = page.getByRole('dialog', { name: title })
    await expect(results).toBeVisible()
    await results.getByRole('button', { name: over.board }).click()
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect(button(page, over.results)).toBeVisible()
  }
})
