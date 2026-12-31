/**
 * Caravanas y Fronteras on the flat board. First the panel of each scenario beside the contract's own
 * views, then every kind of move, made once by a person against bots on the real server. Dice, cards
 * and the order of the deck decide when a move is possible, so the state of those games is prepared in
 * the database: `deal` of support/game-state.ts. The server and its engine judge every move.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import {
  authHeaders,
  createRoom,
  expect,
  gamePage,
  registerUser,
  storeFinishedGame,
  test,
  type APIRequestContext,
  type Page,
  type TestUser,
} from './fixtures'
import { deal, giveCards, readState, type Cards, type State } from './support/game-state'

const text = t.caravanas
type Scenario = keyof typeof text.scenarios
const SCENARIOS = Object.keys(text.scenarios) as Scenario[]

interface Order {
  origin: number
  destination: number
}
/** What lies on the table: the parts of every scenario together, because a test knows its own. */
interface Table {
  coins: number[]
  charters: number[]
  prices: Cards
  favours: number[]
  lanterns: number[]
  raiders: number[]
  wagons: { corner: number; level: number; load: Order[] }[]
  open: Order[]
  /** Orders in the state, and only their number in a view. */
  closed: Order[] & number
}

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
/** The sheet of vellum at the left of a wide table. */
const panel = (page: Page) => page.getByRole('region', { name: text.name, exact: true })
/** The strip of a small screen, which opens the rest. */
const strip = (page: Page) =>
  page.getByRole('button', { name: new RegExp(`^${t.game.screen.guide(text.name)}`) })

test.describe('the panel says what the view says', () => {
  const contracts = fileURLToPath(new URL('../../contracts/examples', import.meta.url))
  const read = (path: string) => JSON.parse(readFileSync(`${contracts}/${path}.json`, 'utf8'))
  const message = (name: string, changes = {}) => ({
    type: 'message',
    message: { ...read(`socket/ServerMessage/${name}`), ...changes },
  })
  const viewOf = (scenario: Scenario) => read(`engine/View/caravanas_${scenario}_gift.owner`)

  async function show(page: Page, view: { public: { players: object[] } }, recent: object[] = []) {
    const { game_id, players } = message('seat_snapshot').message
    const snapshot = { view, players: players.slice(0, view.public.players.length) }
    await run(page, [
      { type: 'token', token: 'one' },
      { type: 'follow', target: { type: 'game', game_id } },
      { type: 'opened' },
      message('welcome'),
      message('seat_snapshot', { ...snapshot, recent }),
    ])
  }

  async function run(page: Page, script: object[]) {
    await page.goto('/dev/partida')
    await page.getByLabel(t.connection.dev.script).fill(JSON.stringify(script))
    await button(page, t.connection.dev.show).click()
    await expect(gamePage(page).board).toBeVisible()
  }

  /** What the panel must say of each scenario, from the numbers of its view. */
  const SAID: Record<Scenario, (table: Table, me: number) => string[]> = {
    open_road: () => [],
    duel: ({ favours }, me) => [text.panel.favours(favours[me])],
    fair: ({ prices }) =>
      (['wood', 'brick', 'wool', 'wheat', 'ore'] as const).map(resource =>
        text.panel.price(resource, prices[resource])
      ),
    river_mills: () => [text.panel.noKeeper],
    lanterns: ({ lanterns }, me) => [text.panel.ofLanterns(lanterns[me], 6)],
    coast_fires: ({ raiders }) => [
      text.panel.raidedHexes(raiders.filter(count => count > 0).length),
    ],
    workshops: ({ closed, wagons }, me) => [
      text.panel.closedOrders(closed),
      text.panel.wagon(wagons[me].level),
    ],
  }

  for (const scenario of SCENARIOS) {
    test(`${scenario}: on a wide table, on a phone, and in the help`, async ({ page }) => {
      const view = viewOf(scenario)
      const { table, chronicles } = view.public.expansion
      const said = SAID[scenario](table, view.seat)
      const next = text.chronicle[chronicles.next as keyof typeof text.chronicle]

      await page.setViewportSize({ width: 1440, height: 900 })
      await show(page, view)
      for (const words of said) await expect(panel(page)).toContainText(words)
      await expect(panel(page)).toContainText(next.name)
      await expect(panel(page)).toContainText(next.about)
      // The pictures of the board come from the sheet of the expansion, and words say the same.
      await expect(page.locator('canvas')).toHaveCount(0)

      await page.setViewportSize({ width: 390, height: 844 })
      await expect(panel(page)).toHaveCount(0)
      await strip(page).click()
      const sheet = page.getByRole('dialog', { name: text.name })
      for (const words of said) await expect(sheet).toContainText(words)
      const { name, help } = text.scenarios[scenario]
      await expect(sheet.getByRole('heading', { name, exact: true })).toBeVisible()
      for (const rule of help) await expect(sheet).toContainText(rule)
      await expect(sheet).toContainText(text.variants.chronicles.about)
      const width = await page.evaluate(() => document.documentElement.scrollWidth)
      expect(width).toBeLessThanOrEqual(390)
    })
  }

  test('who only watches has the panel and the help too', async ({ page }) => {
    const view = read('engine/View/caravanas_workshops_main.spectator')
    const { game_id } = message('spectator_snapshot').message
    await page.setViewportSize({ width: 390, height: 844 })
    await run(page, [
      { type: 'token', token: 'one' },
      { type: 'follow', target: { type: 'game', game_id } },
      { type: 'opened' },
      message('welcome'),
      message('spectator_snapshot', { view, recent: [] }),
    ])
    await strip(page).click()
    const sheet = page.getByRole('dialog', { name: text.name })
    await expect(sheet).toContainText(text.panel.closedOrders(view.public.expansion.table.closed))
    await expect(sheet.getByRole('listitem').filter({ hasText: 'Bruno' })).toContainText(
      text.panel.coins(view.public.expansion.table.coins[1])
    )
    await expect(sheet).toContainText(text.scenarios.workshops.help[0])
  })

  test('the opened bids stay in view: how many of each one, and what the guide paid', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    const paid = { wood: 2, brick: 0, wool: 1, wheat: 0, ore: 0 }
    const opened = { type: 'bids_opened', counts: [0, 3, 1, 2], guide: 1, paid }
    const event = { type: 'expansion', event: { type: 'caravanas', event: opened } }
    await show(page, viewOf('lanterns'), [{ seq: 41, origin: 'player', events: [event] }])
    const bids = panel(page).getByRole('listitem')
    await expect(bids.filter({ hasText: text.panel.bidCount(3) })).toContainText('Bruno')
    await expect(bids.filter({ hasText: text.panel.bidCount(0) })).toContainText('Ana')
    await expect(panel(page)).toContainText(text.panel.paid('Bruno', t.game.resources(paid)))
  })
})

// ---------------------------------------------------------------------------------------------------

/** The state of the engine, as far as these tests change it. */
type Prepared = State & { expansion: { event: string | null; table: Table } }
const RICH = 5

interface Prepare {
  scenario: Scenario
  variants?: Partial<Record<keyof typeof text.variants, boolean>>
  /** Cards of each kind in the hand of the person. */
  cards?: number
  change?: (state: Prepared) => void
}

/** Seat 0 is a person in their action phase, with a settlement; the others are bots. */
async function prepare(api: APIRequestContext, user: TestUser, options: Prepare) {
  const { scenario, variants, cards = RICH, change } = options
  const headers = authHeaders(user)
  const players = scenario === 'duel' ? 2 : 4
  const none = { chronicles: false, gentle_robber: false, harbour_guild: false }
  const { room_id } = await createRoom(api, user, {
    expansion: { type: 'caravanas', scenario, variants: { ...none, ...variants } },
    players,
    turn_seconds: null,
    bots: 'easy',
  })
  for (let seat = 1; seat < players; seat++)
    await api.put(`/rooms/${room_id}/seats/${seat}/bot`, { headers, data: {} })
  const started = await api.post(`/rooms/${room_id}/start`, { headers })
  expect(started.ok(), await started.text()).toBe(true)
  const { game_id } = (await started.json()) as { game_id: string }
  deal(game_id, state => {
    state.phase = { type: 'main', turn: TURN, dice: [2, 3], trade: NO_TRADE }
    giveCards(state, 0, cards)
    change?.(state as Prepared)
  })
  return game_id
}

const bought = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
const TURN = { number: 1, first: 0, active: 0, development_played: false, bought }
const NO_TRADE = { offer: null, proposals: [] }
const phaseOf = (phase: object) => ({
  type: 'expansion',
  turn: TURN,
  phase: { type: 'caravanas', phase },
})

const tableOf = (game: string) => (readState(game) as Prepared).expansion.table
const handOf = (game: string) => readState(game).players[0].resources

async function play(api: APIRequestContext, loginAs: LoginAs, options: Prepare) {
  const user = await registerUser(api)
  const game = await prepare(api, user, options)
  const page = await loginAs(user)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto(`/partida/${game}`)
  // A bid opens its sheet at once, and then the board behind it has no role.
  const board = { name: t.board.label, includeHidden: true }
  await expect(page.getByRole('region', board)).toBeVisible()
  return { game, page }
}
type LoginAs = (user: TestUser) => Promise<Page>

/** The panel for building: a sheet on a phone. */
const openShop = (page: Page) => button(page, t.game.screen.actions.build).click()

test.describe('a person against bots, on a phone', () => {
  test.use({ viewport: { width: 390, height: 844 } })

  test('fair: sells, buys and takes a charter', async ({ api, loginAs }) => {
    const { game, page } = await play(api, loginAs, {
      scenario: 'fair',
      change: ({ expansion: { table } }) => void (table.coins[0] = 20),
    })
    await button(page, text.act.open.fair).click()
    const deals = page.getByRole('dialog', { name: text.act.titles.fair })
    await expect(deals).toContainText(text.panel.deals(3))
    await deals.getByRole('button', { name: text.act.sell('wood', 3) }).click()
    await expect(deals).toContainText(text.panel.deals(2))
    await expect(deals).toContainText(text.panel.coins(23))
    // The price of what was sold fell, and the button says so.
    await expect(deals.getByRole('button', { name: text.act.sell('wood', 2) })).toBeEnabled()
    await deals.getByRole('button', { name: text.act.buy('ore', 4) }).click()
    await expect(deals).toContainText(text.panel.coins(19))
    await page.keyboard.press('Escape')
    await openShop(page)
    await button(page, text.act.charter(14)).click()
    await expect(button(page, text.act.charter(18))).toBeDisabled()
    expect(tableOf(game)).toMatchObject({ prices: { wood: 2, ore: 4 }, deals: 2 })
    expect(tableOf(game).charters[0]).toBe(1)
    expect(tableOf(game).coins[0]).toBe(5)
  })

  test('workshops: loads an order, raises the wagon and buys a card', async ({ api, loginAs }) => {
    const order = { origin: 0, destination: 1 }
    const { game, page } = await play(api, loginAs, {
      scenario: 'workshops',
      change: ({ expansion: { table } }) => {
        const all = [...table.open, ...table.closed]
        const others = all.filter(
          other => other.origin !== order.origin || other.destination !== order.destination
        )
        table.open = [order, ...others.slice(0, 2)]
        table.closed = others.slice(2) as Table['closed']
        table.wagons.forEach((wagon, seat) => {
          wagon.corner = seat === 0 ? 13 : 30
        })
        table.coins[0] = 4
      },
    })
    await button(page, text.act.open.workshops).click()
    await button(page, text.act.loadOrder(order.origin, order.destination)).click()
    await expect(page.getByRole('dialog')).not.toContainText(text.panel.emptyWagon)
    await page.keyboard.press('Escape')
    await openShop(page)
    await button(page, text.act.raise).click()
    await expect(page.getByText(text.act.raiseAbout(3))).toBeVisible()
    await button(page, text.act.buyWithCoins('wheat')).click()
    await expect(button(page, text.act.buyWithCoins('wheat'))).toHaveCount(0)
    expect(tableOf(game).wagons[0]).toMatchObject({ level: 2, load: [order] })
    expect(tableOf(game).coins[0]).toBe(0)
    expect(handOf(game)).toMatchObject({ wheat: RICH + 1, wood: RICH - 1 })
  })

  test('duel: spends favours on the robber and on a card', async ({ api, loginAs }) => {
    const { game, page } = await play(api, loginAs, {
      scenario: 'duel',
      change: state => {
        state.expansion.table.favours[0] = 3
        state.robber = state.board.hexes.findIndex(({ number }) => number !== undefined)
      },
    })
    // The free settlers are there from the start, in words of their own and with no name.
    const { board } = gamePage(page)
    await expect(board.getByText(/de los colonos libres/)).toHaveCount(2)
    await openShop(page)
    await button(page, text.act.banish).click()
    await expect(page.getByText(new RegExp(text.panel.favours(2))).first()).toBeVisible()
    await button(page, text.act.askFavour('ore')).click()
    await expect.poll(() => tableOf(game).favours[0]).toBe(0)
    expect(handOf(game).ore).toBe(RICH + 1)
    const { board: land, robber } = readState(game)
    expect(land.hexes[robber].number).toBeUndefined()
  })

  test('lanterns: seals a bid, and then everybody sees all of them', async ({ api, loginAs }) => {
    const { game, page } = await play(api, loginAs, {
      scenario: 'lanterns',
      change: state => {
        state.phase = phaseOf({
          type: 'bid',
          bids: [0, 1, 2, 3].map(seat => ({ seat, cards: null })),
        })
      },
    })
    // It opens by itself, as a discard does.
    const sheet = page.getByRole('dialog', { name: text.bid.title })
    const add = (resource: 'wood' | 'ore', chosen: number) =>
      sheet.getByRole('button', { name: t.hand.picker.add(resource, chosen, RICH) }).click()
    for (let chosen = 0; chosen < 4; chosen++) await add('wood', chosen)
    await add('ore', 0)
    await button(page, text.bid.send(5)).click()
    await expect(sheet).toHaveCount(0)
    // The bots have no cards, so this one wins and leads.
    await expect
      .poll(() => readState(game).phase)
      .toMatchObject({
        phase: { phase: { type: 'march', guide: 0, steps: 5 } },
      })
    expect(handOf(game)).toMatchObject({ wood: RICH - 4, ore: RICH - 1 })
    await expect(button(page, text.prompt.march.camp)).toBeDisabled()
    await strip(page).click()
    await expect(page.getByRole('dialog')).toContainText(text.panel.bidCount(5))
  })

  test('chronicles: a gift, and a card in place of the dice', async ({ api, loginAs }) => {
    const { game, page } = await play(api, loginAs, {
      scenario: 'open_road',
      variants: { chronicles: true },
      // Few enough to keep them all when the card is a 7.
      cards: 1,
      change: state => {
        const owed = [{ seat: 0, count: 1 }]
        state.phase = phaseOf({ type: 'gift', dice: [1, 1], owed, grow: false })
      },
    })
    await button(page, text.prompt.gift.take('brick')).click()
    await expect.poll(() => readState(game).phase.type).toBe('main')
    expect(handOf(game).brick).toBe(2)
    deal(game, state => {
      state.phase = { type: 'roll', turn: TURN }
    })
    await page.reload()
    await gamePage(page).roll.click()
    await button(page, t.game.screen.tableTalk).click()
    await expect(page.getByRole('region', { name: t.status.log.title })).toContainText('Crónica:')
  })
})

test('a whole game can be seen again, with its panel, to the win', async ({ api, loginAs }) => {
  const ana = await registerUser(api)
  const variants = { chronicles: true, gentle_robber: false, harbour_guild: true }
  const expansion = { type: 'caravanas', scenario: 'lanterns', variants } as const
  const game = await storeFinishedGame(api, [ana, null, null, null], { expansion })
  const page = await loginAs(ana)
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto(`/partida/${game}/repeticion`)
  await expect(panel(page)).toContainText(text.scenarios.lanterns.name)
  await page.keyboard.press('End')
  await expect(panel(page)).toContainText(text.panel.lastBid)
  await expect(gamePage(page).board.locator('[data-thing="caravan"]')).toBeAttached()
  await button(page, t.game.screen.guide(text.name)).click()
  await expect(page.getByRole('dialog')).toContainText(text.variants.harbour_guild.about)
})

test('the room explains the scenario to the host and to the others', async ({ api, loginAs }) => {
  const ana = await registerUser(api)
  const variants = { chronicles: true, gentle_robber: false, harbour_guild: false }
  const expansion = { type: 'caravanas', scenario: 'coast_fires', variants } as const
  const room = await createRoom(api, ana, { expansion })
  const page = await loginAs(ana)
  await page.goto(`/sala/${room.room_id}`)
  await button(page, t.room.settings.expansion.guide).click()
  const guide = page.getByRole('dialog', { name: text.name })
  for (const rule of text.scenarios.coast_fires.help) await expect(guide).toContainText(rule)
  await expect(guide).toContainText(text.chronicle.amnesty.about)
})
