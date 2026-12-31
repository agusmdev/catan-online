/** Games of 5 and 6: the room, the larger island and the partner's part of a turn (rules.md section 17). */
import { t } from '../src/i18n/es'
import {
  createRoom,
  expect,
  gamePage,
  joinRoom,
  registerUser,
  startGame,
  test,
  type TestUser,
} from './fixtures'
import { deal, giveCards } from './support/game-state'

const text = t.room

test('a room for six: only the random island, and two more colours', async ({ api, loginAs }) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const room = await createRoom(api, ana)
  await joinRoom(api, luis, room.code)
  const [host, friend] = [await loginAs(ana), await loginAs(luis)]
  for (const page of [host, friend]) await page.goto(`/sala/${room.room_id}`)
  const colours = friend.getByRole('radio', { name: /^(Azul|Rojo|Naranja|Blanco|Verde|Marrón)/ })
  await expect(colours).toHaveCount(4)

  // The beginner board gives way: with 6 it cannot be chosen.
  await host.getByText(text.settings.board.fixed, { exact: true }).click()
  await expect(friend.getByText(text.settings.board.fixedText)).toBeVisible()
  await host.getByText('6', { exact: true }).click()
  await expect(friend.getByText(text.settings.board.largeText)).toBeVisible()
  await expect(host.getByRole('radio', { name: text.settings.board.fixed })).toBeDisabled()
  await expect(friend.getByRole('listitem').filter({ hasText: /Lugar \d/ })).toHaveCount(6)
  await expect(colours).toHaveCount(6)
  await friend
    .locator('label')
    .filter({ has: friend.getByRole('radio', { name: 'Verde' }) })
    .click()
  await expect(host.getByRole('listitem').filter({ hasText: 'Lugar 2' })).toContainText('Verde')

  for (const seat of [2, 3, 4, 5])
    await host.getByRole('button', { name: text.seats.addBotAt(seat) }).click()
  await friend.getByRole('button', { name: text.ready.action, exact: true }).click()
  await host.getByRole('button', { name: text.begin.action, exact: true }).click()
  for (const page of [host, friend]) await expect(page).toHaveURL(/\/partida\//)
})

test('the partner builds and trades with the bank, but not with players', async ({
  api,
  loginAs,
}) => {
  test.setTimeout(90_000)
  // One after the other: six passwords to hash at once make the server refuse the next spec's.
  const users: TestUser[] = []
  while (users.length < 6) users.push(await registerUser(api))
  const game = await startGame(api, users, 'variable')
  // Seat 0 had its turn. Its partner is seat 3 (R-BIG-8), and then the turn is of seat 1.
  deal(game, state => {
    const bought = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
    const turn = { number: 1, first: 0, active: 0, development_played: false, bought }
    state.phase = {
      type: 'main',
      turn,
      dice: [3, 5],
      trade: { offer: null, proposals: [] },
    } as never
    giveCards(state, 3, 4)
  })
  const [owner, partner, next] = [
    await loginAs(users[0]),
    await loginAs(users[3]),
    await loginAs(users[1]),
  ]
  for (const page of [owner, partner, next]) await page.goto(`/partida/${game}`)

  // The whole island is there, for who reads it: 30 hexes in 7 rows, and 11 harbours.
  await expect(gamePage(owner).board.locator('ul').first().getByRole('listitem')).toHaveCount(7)
  await expect(gamePage(owner).board.locator('ul').nth(1).getByRole('listitem')).toHaveCount(11)

  // The partner has to see the change, not only what came of it.
  await expect(partner.getByText(t.status.turn.theirs.main(users[0].name)).first()).toBeAttached()
  await gamePage(owner).end.click()
  const asked = t.status.turn.mine.partner
  const said = partner.getByTestId('aloud')
  await expect(said).toContainText(`${t.aloud.yourTurn} ${asked}`)
  await expect(partner.getByText(asked).and(partner.locator(':visible')).first()).toBeVisible()
  await expect(owner.getByText(t.status.turn.theirs.partner(users[3].name))).toBeVisible()
  await expect(gamePage(partner).roll).toHaveCount(0)
  // The bank is all that they may trade with (R-BIG-10).
  await partner.getByRole('button', { name: t.game.screen.actions.trade, exact: true }).click()
  await expect(partner.getByText(t.trade.supply.give)).toBeVisible()
  await expect(partner.getByRole('tab', { name: t.trade.tabs.players })).toHaveCount(0)
  const { supply } = t.trade
  await partner.getByRole('radio', { name: supply.giveOption('wood', 4, 4) }).press('Space')
  await partner
    .getByRole('radio', { name: supply.getOption('ore', 'two_or_more'), exact: true })
    .press('Space')
  await partner.getByRole('button', { name: supply.swapFor({ wood: 4 }, { ore: 1 }) }).click()
  await expect(gamePage(partner).hand).toContainText('5')
  await gamePage(partner).end.click()
  await expect(gamePage(next).roll).toBeVisible()
  await expect(gamePage(owner).roll).toHaveCount(0)
})

test.describe('on a small phone', () => {
  test.use({ viewport: { width: 360, height: 740 }, hasTouch: true })

  test('the question about a place never lies on the island', async ({ api, loginAs }) => {
    test.setTimeout(90_000)
    const users: TestUser[] = []
    while (users.length < 6) users.push(await registerUser(api))
    const game = await startGame(api, users, 'variable')
    deal(game, state => {
      state.phase = { type: 'setup_settlement', first: 0, round: 1, active: 0 } as never
    })
    const page = await loginAs(users[0])
    await page.goto(`/partida/${game}`)

    const bar = page.locator('p[role=status]').locator('xpath=../..')
    const places = page.locator('[data-table="board"] [data-target]')
    /** How far the lowest place is above the bar. */
    const air = async () => {
      const [boxes, top] = await Promise.all([
        places.evaluateAll(all => all.map(one => one.getBoundingClientRect())),
        bar.evaluate(element => element.getBoundingClientRect().top),
      ])
      return top - Math.max(...boxes.map(({ y, height }) => y + height / 2))
    }
    // The whole island is free: 80 corners. Five rows of seats leave it little room.
    await expect(places).toHaveCount(80)
    await expect.poll(air).toBeGreaterThan(0)
    // With a place chosen the bar says what it gives, on two rows.
    await places.last().tap()
    await expect(page.locator('[data-target][aria-pressed="true"]')).toHaveCount(1)
    await expect(page.getByRole('button', { name: t.placing.confirmHere.settlement })).toBeVisible()
  })
})
