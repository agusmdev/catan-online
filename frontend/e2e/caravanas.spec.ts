/**
 * Caravanas y Fronteras: the screen, and every move on both boards. First the panel of each scenario
 * beside the contract's own views, then every kind of move, made by a person against bots on the real
 * server, and those with a place on the board once on each board. Dice, cards and the order of the deck
 * decide when a move is possible, so the state of those games is prepared in the database: `deal` of
 * support/game-state.ts. The server and its engine judge every move.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import type { BoardView } from '../src/types/board-view'
import {
  authHeaders,
  createRoom,
  expect,
  gamePage,
  joinRoom,
  registerUser,
  storeFinishedGame,
  test,
  type APIRequestContext,
  type Locator,
  type Page,
  type TestUser,
} from './fixtures'
import { deal, draw, giveCards, readState, sql, type Cards, type State } from './support/game-state'

/** What touches what on the small island. */
const BOARD = JSON.parse(
  readFileSync(fileURLToPath(new URL('../../contracts/board.json', import.meta.url)), 'utf8')
) as {
  hexes: { corners: number[] }[]
  corners: { edges: number[] }[]
  edges: { corners: number[]; neighbours: number[] }[]
}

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
  bundles: number[]
  wagons: { corner: number; strength: number; load: Order[] }[]
  open: Order[]
  mills: number[]
  beacons: (number | null)[]
  riders: { edge: number; seat: number; rode: boolean }[]
  paved: number[]
  caravan: number
  guide: number | null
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
    lanterns: ({ lanterns }, me) => [text.panel.ofLanterns(lanterns[me], 3)],
    coast_fires: ({ bundles }) => [text.panel.wrecks(bundles.filter(count => count > 0).length)],
    workshops: ({ closed, wagons }, me) => [
      text.panel.closedOrders(closed),
      text.panel.strength(wagons[me].strength),
      text.panel.ofWorkshops(0, 5),
    ],
  }

  /** On screen, and not only for a screen reader. */
  async function seen(words: Locator) {
    await expect(words).toBeVisible()
    expect((await words.boundingBox())?.width).toBeGreaterThan(30)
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
      // For the eye too: without it, it reads as what happens now.
      await seen(panel(page).getByText(text.panel.nextTitle, { exact: true }))
      // The dice of the roll stay while the gifts are chosen.
      const { dice } = view.public.phase.phase.phase
      await expect(
        page.getByRole('img', { name: t.design.parts.dice(dice[0], dice[1]) })
      ).toBeVisible()
      await expect(panel(page)).toContainText(next.about)
      // The pictures of the board come from the sheet of the expansion, and words say the same.
      await expect(page.locator('canvas')).toHaveCount(0)

      await page.setViewportSize({ width: 390, height: 844 })
      await expect(panel(page)).toHaveCount(0)
      await seen(strip(page).getByText(text.panel.nextShort(next.name)))
      await strip(page).click()
      const sheet = page.getByRole('dialog', { name: text.name })
      for (const words of said) await expect(sheet).toContainText(words)
      const { name, help, start } = text.scenarios[scenario]
      await expect(sheet.getByRole('heading', { name, exact: true })).toBeVisible()
      for (const rule of [...help, start]) await expect(sheet).toContainText(rule)
      await expect(sheet).toContainText(text.variants.chronicles.about)
      const width = await page.evaluate(() => document.documentElement.scrollWidth)
      expect(width).toBeLessThanOrEqual(390)
    })
  }

  test('who only watches has the panel and the help too', async ({ page }) => {
    const view = read('engine/View/caravanas_workshops_main.spectator')
    const { game_id } = message('spectator_snapshot').message
    // Nothing of the reader's own, and no chronicles: the strip has a name all the same.
    view.public.expansion.chronicles = null
    view.public.expansion.event = null
    view.public.expansion.variants.chronicles = false
    await page.setViewportSize({ width: 390, height: 844 })
    await run(page, [
      { type: 'token', token: 'one' },
      { type: 'follow', target: { type: 'game', game_id } },
      { type: 'opened' },
      message('welcome'),
      message('spectator_snapshot', { view, recent: [] }),
    ])
    await seen(strip(page).getByText(text.scenarios.workshops.name))
    await strip(page).click()
    const sheet = page.getByRole('dialog', { name: text.name })
    await expect(sheet).toContainText(text.panel.closedOrders(view.public.expansion.table.closed))
    await expect(sheet.getByRole('listitem').filter({ hasText: 'Bruno' })).toContainText(
      text.panel.coins(view.public.expansion.table.coins[1])
    )
    await expect(sheet).toContainText(text.scenarios.workshops.help[0])
  })

  test('a 7 closes the chapter: no number is out until the next card', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    const view = viewOf('open_road')
    view.public.expansion.chronicles.drawn = [
      [1, 1],
      [2, 3],
      [3, 4],
    ]
    await show(page, view)
    await expect(panel(page)).toContainText(text.panel.drawnChronicles([]))
    await expect(panel(page)).not.toContainText(text.panel.drawnChronicles([2, 5]))
  })

  test('the fair shows where it goes next, on the board and in words', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    const view = viewOf('fair')
    // The end of the way of CF-FAIR-4: after hex 10 comes the first, hex 5.
    view.public.expansion.table.hex = 10
    await show(page, view)
    const { board } = gamePage(page)
    await expect(board.locator('[data-thing="next-fair"]')).toHaveCount(1)
    const land = view.public.board.hexes[5]
    const name =
      land.type === 'land' ? t.board.hex(land.terrain, land.number) : t.board.hex('desert')
    await expect(board.getByText(text.board.nextFair(name))).toBeAttached()
    await expect(panel(page).getByText(text.panel.nextFair(name))).toBeInViewport({ ratio: 1 })
  })

  test('with text at 200% the signs of the plates and the cards to buy grow with it', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    const view = viewOf('duel')
    view.public.expansion.table.favours = [3, 3]
    const turn = { ...view.public.phase.turn, active: view.seat }
    view.public.phase = { type: 'main', turn, dice: [4, 4], trade: NO_TRADE }
    view.public.must_act = [view.seat]
    await show(page, view)
    await page.evaluate(() => {
      document.documentElement.style.fontSize = '200%'
    })
    const plate = page.locator('[data-plate]').first()
    const signOf = (name: string) => plate.locator(`svg:has(use[href$="#${name}"])`)
    const [knight, favour] = [
      await signOf('knight').boundingBox(),
      await signOf('favour').boundingBox(),
    ]
    expect(favour!.width).toBeGreaterThan(knight!.width * 0.75)

    await openShop(page)
    const buy = button(page, text.act.askFavour('ore'))
    await buy.scrollIntoViewIfNeeded()
    const [box, sign] = [await buy.boundingBox(), await buy.locator('span').first().boundingBox()]
    expect(sign!.y).toBeGreaterThanOrEqual(box!.y)
    expect(sign!.y + sign!.height).toBeLessThanOrEqual(box!.y + box!.height)
  })

  test('the log says which workshop a paved road reached, and that the round is closed', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    const paved = (workshop: number | null, closed: boolean) => ({
      type: 'expansion',
      event: {
        type: 'caravanas',
        event: { type: 'road_paved', seat: 1, edge: 20, workshop, closed },
      },
    })
    const ways = [
      { workshop: null, closed: false },
      { workshop: 2, closed: false },
      { workshop: 4, closed: true },
    ]
    const moves = ways.map(({ workshop, closed }, index) => ({
      seq: 40 + index,
      origin: 'player',
      events: [paved(workshop, closed)],
    }))
    await show(page, viewOf('workshops'), moves)
    const who = { name: 'Bruno', me: false }
    await page.getByRole('button', { name: new RegExp(`^${t.game.screen.log}`) }).click()
    // The scroll and the list in it have the same name.
    const log = page.getByRole('region', { name: t.status.log.title }).last()
    for (const { workshop, closed } of ways)
      await expect(log).toContainText(text.event.road_paved(who, workshop, closed))
  })

  test('a ship by the light, in the dark, and over a full beach: the log tells them apart', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    const cards = { wood: 0, brick: 0, wool: 2, wheat: 0, ore: 0 }
    const came = (seq: number, own: object) => ({
      seq,
      origin: 'player',
      events: [
        {
          type: 'expansion',
          event: { type: 'caravanas', event: { type: 'ship_came', hex: 0, ...own } },
        },
      ],
    })
    await show(page, viewOf('coast_fires'), [
      came(40, { bundles: 0, wrecked: false, beacon: 1, gains: [{ seat: 1, cards }] }),
      came(41, { bundles: 1, wrecked: true, beacon: null, gains: [] }),
      came(42, { bundles: 2, wrecked: false, beacon: null, gains: [] }),
    ])
    const { ship_came } = text.event
    await page.getByRole('button', { name: new RegExp(`^${t.game.screen.log}`) }).click()
    const log = page.getByRole('region', { name: t.status.log.title }).last()
    const keeper = { name: 'Bruno', me: false }
    await expect(log).toContainText(ship_came(false, keeper, t.game.resources(cards)))
    await expect(log).toContainText(ship_came(true, null))
    await expect(log).toContainText(ship_came(false, null))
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
type Prepared = State & {
  roads: (number | null)[]
  expansion: { event: string | null; table: Table }
}
const RICH = 5

interface Prepare {
  scenario: Scenario
  variants?: Partial<Record<keyof typeof text.variants, boolean>>
  /** 4, or 2 in a duel. */
  players?: 2 | 4 | 5 | 6
  /** The clock of a turn. None. */
  seconds?: number
  /** Cards of each kind in the hand of the person. */
  cards?: number
  change?: (state: Prepared) => void
}

/** Seat 0 is a person in their action phase, with a settlement; the others are bots. */
async function prepare(api: APIRequestContext, user: TestUser, options: Prepare) {
  const { scenario, variants, cards = RICH, seconds = null, change } = options
  const headers = authHeaders(user)
  const { players = scenario === 'duel' ? 2 : 4 } = options
  const none = { chronicles: false, truce: false, harbour_guild: false }
  const { room_id } = await createRoom(api, user, {
    expansion: { type: 'caravanas', scenario, variants: { ...none, ...variants } },
    players,
    turn_seconds: seconds,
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
  // The dice of the start chose who begins, and the server still waits for them.
  const { phase } = readState(game_id) as { phase: { phase?: { phase: { bids?: Bid[] } } } }
  const awaited = phase.phase?.phase.bids?.map(({ seat }) => seat) ?? [0]
  sql(`UPDATE games SET awaited_seats = '{${awaited.join()}}' WHERE id = '${game_id}'`)
  return game_id
}
interface Bid {
  seat: number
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
  return { game, page, name: user.name }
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

  test('workshops: loads an order and buys a card', async ({ api, loginAs }) => {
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
        table.coins[0] = 6
      },
    })
    await button(page, text.act.open.workshops).click()
    await button(page, text.act.loadOrder(order.origin, order.destination)).click()
    await expect(page.getByRole('dialog')).not.toContainText(text.panel.emptyWagon)
    await page.keyboard.press('Escape')
    await openShop(page)
    // Rich enough, but the wagon stands at no road of its player: the row says what to do.
    const sheet = page.getByRole('dialog', { name: t.hand.buy.title })
    await expect(sheet.getByText(text.act.needs.pave)).toBeVisible()
    await button(page, text.act.buyWithCoins('wheat')).click()
    await expect(sheet.getByText(text.act.missingCoins(4))).toBeVisible()
    await expect(button(page, text.act.buyWithCoins('wheat'))).toHaveCount(0)
    expect(tableOf(game).wagons[0]).toMatchObject({ load: [order] })
    expect(tableOf(game).coins[0]).toBe(0)
    expect(handOf(game)).toMatchObject({ wheat: RICH + 1, wood: RICH })
  })

  test('duel: spends favours on the settlers and on a card', async ({ api, loginAs }) => {
    const { game, page } = await play(api, loginAs, {
      scenario: 'duel',
      change: ({ expansion: { table } }) => void (table.favours[0] = 3),
    })
    // The free settlers are there from the start, in words of their own and with no name.
    const { board, places } = gamePage(page)
    await expect(board.getByText(/de los colonos libres/)).toHaveCount(2)
    await openShop(page)
    await button(page, text.act.askFavour('ore')).click()
    await expect(button(page, text.act.askFavour('ore'))).toHaveCount(0)
    await button(page, text.act.settlers).click()
    // The sheet makes room for the board, which asks where they grow.
    await expect(places.first()).toBeVisible()
    const place = await places.first().getAttribute('data-target')
    await put(page, text.place.confirm.settlers, place ?? '')
    await expect.poll(() => readState(game).phase.type).toBe('main')
    await expect(board.getByText(/de los colonos libres/)).toHaveCount(3)
    expect(tableOf(game).favours[0]).toBe(0)
    expect(handOf(game).ore).toBe(RICH + 1)
  })

  test('lanterns: seals a bid, and then everybody sees all of them', async ({ api, loginAs }) => {
    const { game, page, name } = await play(api, loginAs, {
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
    const rows = page.getByRole('dialog').getByRole('listitem')
    // The exact words, because the help says "0 a 5 cartas" too.
    const withBid = (count: number) =>
      rows.filter({ has: page.getByText(text.panel.bidCount(count), { exact: true }) })
    await expect(withBid(5)).toContainText(name)
    await expect(withBid(0)).toHaveCount(3)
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
    // The card itself is turned over, and no dice fall.
    await expect(page.locator('[data-motion="drawn"]')).toBeAttached()
    await expect(page.locator('[data-motion="dice"]')).toHaveCount(0)
    await button(page, t.game.screen.tableTalk).click()
    await expect(page.getByRole('region', { name: t.status.log.title })).toContainText('Crónica:')
  })
})

/** Chooses the offered places one after the other with the keyboard, and confirms the last one. */
async function put(page: Page, confirm: string, ...places: string[]) {
  for (const place of places) await page.locator(`[data-target="${place}"]`).press('Enter')
  await button(page, t.placing.here(confirm)).click()
}
/** Its button in the panel for building, which is a sheet on a small screen. */
async function offer(page: Page, confirm: string, name: string) {
  const isWide = (page.viewportSize()?.width ?? 0) >= 1024
  if (!isWide) await openShop(page)
  return button(page, t.hand.buy.offerNamed(confirm, name))
}
/** Asks for it with the keyboard, which the page then takes to the first place. Who presses before that presses the first one. */
async function ask(page: Page, confirm: string, name: string) {
  await (await offer(page, confirm, name)).press('Enter')
  await expect(page.locator('[data-target]:focus')).toHaveCount(1)
}
const { confirm } = text.place
const settle = (state: Prepared, corner: number) => {
  state.buildings[corner] = { seat: 0, piece: 'settlement' }
}

async function bidTwo(page: Page) {
  const sheet = page.getByRole('dialog', { name: text.bid.title })
  for (let chosen = 0; chosen < 2; chosen++)
    await sheet
      .getByRole('button', { name: t.hand.picker.add('wood', chosen, RICH) })
      .press('Enter')
  await button(page, text.bid.send(2)).press('Enter')
}

const BOARDS = [
  { boardView: 'flat', viewport: { width: 1440, height: 900 } },
  // Small: these browsers draw the table with the processor.
  { boardView: 'low', viewport: { width: 400, height: 640 } },
] as const satisfies { boardView: BoardView; viewport: object }[]

for (const { boardView, viewport } of BOARDS) {
  test.describe(`what goes on a place of the ${boardView} board`, () => {
    test.use({ boardView, viewport })
    const isFlat = boardView === 'flat'
    test.beforeEach(() => void test.setTimeout(isFlat ? 30_000 : 120_000))

    /** On the flat board each piece is an element. The table is a picture: caravanas3d.spec.ts looks at it. */
    async function stands(page: Page, piece: string) {
      const { board } = gamePage(page)
      if (isFlat) await expect(board.locator(piece)).toBeAttached()
      else await expect(board).toHaveAttribute('data-view', boardView)
    }
    /** The place is chosen on the board of this group, not on the one that stands in for it. */
    async function isThere(page: Page) {
      if (isFlat) return
      await expect(page.locator('canvas')).toBeVisible({ timeout: 60_000 })
      await expect(page.getByText(t.board.view.loading)).toHaveCount(0)
      // Also behind an open sheet, where it has no role.
      await expect(page.locator(`[data-view=${boardView}]`)).toBeVisible({ timeout: 30_000 })
    }

    test('river_mills: a bridge and a mill', async ({ api, loginAs }) => {
      // The river begins at corner 13, and its first stretch is edge 20 (CF-MILL-1).
      const { game, page } = await play(api, loginAs, {
        scenario: 'river_mills',
        change: state => settle(state, 13),
      })
      await isThere(page)
      const { board } = gamePage(page)
      await ask(page, confirm.build, text.act.bridge)
      await put(page, confirm.build, 'edge-20')
      await stands(page, '[data-piece="edge-20"]')
      await ask(page, confirm.build, text.act.mill)
      await put(page, confirm.build, 'corner-13')
      await stands(page, '[data-thing="mill-13"]')
      await expect(board.getByText(/^Molino de color/)).toBeAttached()
      expect(tableOf(game).mills).toEqual([13])
      expect(handOf(game)).toMatchObject({ wood: RICH - 3, brick: RICH - 1, ore: RICH - 2 })
    })

    test('coast_fires: recruits a rider, and one rides in two steps', async ({ api, loginAs }) => {
      const { hexes, corners } = BOARD
      let [hex, home] = [0, 0]
      const { game, page } = await play(api, loginAs, {
        scenario: 'coast_fires',
        change: state => {
          hex = [0, 1, 2].find(id => state.board.hexes[id].number !== undefined) ?? 0
          ;[home] = hexes[hex].corners
          settle(state, home)
          state.expansion.table.bundles[hex] = 1
        },
      })
      await isThere(page)
      const [edge] = corners[home].edges
      await ask(page, confirm.recruit, text.act.recruit)
      await put(page, confirm.recruit, `edge-${edge}`)
      // It picks up the last bundle, so the fire of its player burns.
      await stands(page, `[data-thing="beacon-${hex}"]`)
      expect(tableOf(game).beacons[hex]).toBe(0)
      // One that was recruited now rests until the next turn (CF-FIRE-5).
      await expect(await offer(page, confirm.ride, text.act.ride)).toBeDisabled()
      deal(game, state => ((state as Prepared).expansion.table.riders[0].rode = false))
      await page.reload()
      await isThere(page)
      await ask(page, confirm.ride, text.act.ride)
      const [next] = BOARD.edges[edge].neighbours
      await put(page, confirm.ride, `edge-${edge}`, `edge-${next}`)
      await stands(page, `[data-thing="rider-${next}"]`)
      expect(tableOf(game).riders).toEqual([{ edge: next, seat: 0, rode: true }])
    })

    test('workshops: drives the wagon and paves a road', async ({ api, loginAs }) => {
      const [road, way] = BOARD.corners[13].edges
      const { game, page } = await play(api, loginAs, {
        scenario: 'workshops',
        change: state => {
          state.roads[road] = 0
          state.expansion.table.coins[0] = 4
          state.expansion.table.wagons.forEach((wagon, seat) => {
            wagon.corner = seat === 0 ? 13 : 30
            wagon.strength = 6
          })
        },
      })
      await isThere(page)
      await ask(page, confirm.pave, text.act.pave)
      await put(page, confirm.pave, `edge-${road}`)
      await expect.poll(() => tableOf(game).paved).toEqual([road])
      expect(tableOf(game).coins[0]).toBe(0)
      // Corner 13 is the first workshop: the paved road joins it (CF-SHOP-9).
      if (isFlat) await expect(panel(page)).toContainText(text.panel.ofWorkshops(1, 5))
      await ask(page, confirm.drive, text.act.drive)
      await put(page, confirm.drive, `edge-${way}`)
      const there = BOARD.edges[way].corners.find(corner => corner !== 13)
      await expect.poll(() => tableOf(game).wagons[0].corner).toBe(there)
      // Across country a step costs 3 of the 6 (CF-SHOP-4).
      expect(tableOf(game).wagons[0].strength).toBe(3)
      if (isFlat) await expect(panel(page)).toContainText(text.panel.strength(3))
    })

    test('lanterns: the guide leads the caravan and camps', async ({ api, loginAs }) => {
      const { game, page } = await play(api, loginAs, {
        scenario: 'lanterns',
        change: state => {
          state.expansion.table.guide = 0
          const bids = [0, 1, 2, 3].map(seat => ({ seat, cards: null }))
          // While a place is asked for, no table takes that of the flat board. So there it begins
          // with the bid.
          state.phase = isFlat
            ? phaseOf({ type: 'march', guide: 0, steps: 2, used: [] })
            : phaseOf({ type: 'bid', bids })
        },
      })
      await isThere(page)
      if (!isFlat) await bidTwo(page)
      const { caravan } = tableOf(game)
      const [edge] = BOARD.corners[caravan].edges
      await put(page, confirm.lead, `edge-${edge}`)
      const camp = button(page, text.prompt.march.camp)
      await expect(camp).toBeEnabled()
      await camp.click()
      await expect.poll(() => readState(game).phase.type).toBe('roll')
      expect(BOARD.edges[edge].corners).toContain(tableOf(game).caravan)
      expect(tableOf(game).caravan).not.toBe(caravan)
    })

    test('duel: the free settlers grow where the player says', async ({ api, loginAs }) => {
      const { game, page } = await play(api, loginAs, {
        scenario: 'duel',
        change: state => {
          const owed = [{ seat: 0, count: 1 }]
          // After a gift they grow too: the table comes before they do.
          state.phase = isFlat
            ? phaseOf({ type: 'settlers', dice: [2, 2] })
            : phaseOf({ type: 'gift', dice: [2, 2], owed, grow: true })
        },
      })
      await isThere(page)
      if (!isFlat) await button(page, text.prompt.gift.take('brick')).press('Enter')
      const { places, board } = gamePage(page)
      const place = await places.first().getAttribute('data-target')
      await put(page, confirm.settlers, place ?? '')
      await expect.poll(() => readState(game).phase.type).toBe('main')
      expect((readState(game) as Prepared).roads.filter(seat => seat === 2)).toHaveLength(1)
      await expect(board.getByText(/de los colonos libres/)).toHaveCount(3)
    })
  })
}

/** All that a screen reader is told from now on. */
async function hear(page: Page): Promise<() => Promise<string[]>> {
  const said = await page.getByTestId('aloud').evaluateHandle(aloud => {
    const all: string[] = []
    new MutationObserver(() => {
      const now = aloud.textContent ?? ''
      if (now && now !== all.at(-1)) all.push(now)
    }).observe(aloud, { subtree: true, childList: true, characterData: true })
    return all
  })
  return () => said.jsonValue()
}

const bidding = (seats: number) => (state: Prepared) => {
  const bids = Array.from({ length: seats }, (_, seat) => ({ seat, cards: null }))
  state.phase = phaseOf({ type: 'bid', bids })
}
const addCard = (page: Page, resource: 'wood' | 'ore', chosen: number, held = RICH) =>
  button(page, t.hand.picker.add(resource, chosen, held)).click()
/** The clock of the person ends now, as if they had thought for so long. */
const runOut = (game: string) => {
  sql(
    `UPDATE game_seats SET clock_deadline = now() - interval '9 s' WHERE game_id = '${game}' AND clock_deadline IS NOT NULL`
  )
  sql(`UPDATE games SET deadline = now() - interval '9 s' WHERE id = '${game}'`)
}

test.describe('when something goes wrong', () => {
  test.use({ viewport: { width: 390, height: 844 } })

  test('a bid that is refused is not lost: the player bids again', async ({ api, loginAs }) => {
    const { game, page } = await play(api, loginAs, { scenario: 'lanterns', change: bidding(4) })
    await addCard(page, 'wood', 0)
    // The cards are gone, and this screen does not know it yet.
    deal(game, state => giveCards(state, 0, 0))
    await button(page, text.bid.send(1)).click()
    await expect(page.getByText(t.game.screen.failed.why.not_enough_cards)).toBeVisible()
    expect(readState(game).phase).toMatchObject({ phase: { phase: { type: 'bid' } } })
    await expect(button(page, text.bid.send(1))).toBeEnabled()
  })

  test('a lost line keeps the chosen cards, and the bid goes out when it is back', async ({
    api,
    loginAs,
  }) => {
    test.setTimeout(90_000)
    const { game, page } = await play(api, loginAs, { scenario: 'lanterns', change: bidding(4) })
    await addCard(page, 'wood', 0)
    await page.context().setOffline(true)
    const sheet = page.getByRole('dialog', { name: text.bid.title })
    await expect(sheet.getByText(t.connection.note.reconnecting)).toBeVisible({ timeout: 25_000 })
    await page.context().setOffline(false)
    await expect(sheet.getByText(t.connection.note.reconnecting)).toBeHidden({ timeout: 20_000 })
    await button(page, text.bid.send(1)).click()
    await expect.poll(() => handOf(game).wood).toBe(RICH - 1)
  })

  test('the clock runs out in a bid: no cards are bid, and the reader hears it', async ({
    api,
    loginAs,
  }) => {
    const { game, page } = await play(api, loginAs, {
      scenario: 'lanterns',
      seconds: 60,
      change: bidding(4),
    })
    const heard = await hear(page)
    await addCard(page, 'wood', 0)
    runOut(game)
    await expect(page.getByRole('dialog', { name: text.bid.title })).toHaveCount(0)
    await expect.poll(async () => (await heard()).join(' ')).toContain(t.aloud.timeOver)
    expect(handOf(game).wood).toBe(RICH)
  })

  test('the clock camps for the guide, who hears that the time is over', async ({
    api,
    loginAs,
  }) => {
    const { game, page } = await play(api, loginAs, {
      scenario: 'lanterns',
      seconds: 60,
      change: state => {
        state.expansion.table.guide = 0
        state.phase = phaseOf({ type: 'march', guide: 0, steps: 3, used: [] })
      },
    })
    const [edge] = BOARD.corners[tableOf(game).caravan].edges
    await put(page, confirm.lead, `edge-${edge}`)
    await expect(button(page, text.prompt.march.camp)).toBeEnabled()
    const heard = await hear(page)
    runOut(game)
    await expect.poll(async () => (await heard()).join(' ')).toContain(t.aloud.timeOver)
  })

  test('the clock rolls a chronicle for the reader, who hears that it did', async ({
    api,
    loginAs,
  }) => {
    const { game, page } = await play(api, loginAs, {
      scenario: 'open_road',
      variants: { chronicles: true },
      cards: 1,
      seconds: 60,
      change: state => {
        state.phase = { type: 'roll', turn: TURN }
      },
    })
    const heard = await hear(page)
    runOut(game)
    await expect.poll(async () => (await heard()).join(' ')).toContain(t.aloud.timeOver)
  })

  test('the bids of the others do not repeat the question to who still chooses', async ({
    api,
    loginAs,
  }) => {
    const { game, page } = await play(api, loginAs, { scenario: 'lanterns', change: bidding(4) })
    const heard = await hear(page)
    await expect
      .poll(() => JSON.stringify(readState(game).phase).match(/"cards":null/g)?.length)
      .toBe(1)
    await expect(page.getByRole('dialog', { name: text.bid.title })).toBeVisible()
    const times = (await heard()).join(' ').split(text.prompt.bid.own).length - 1
    expect(times).toBeLessThanOrEqual(1)
  })

  test('a tap that comes just after a sale sells nothing at the new price', async ({
    api,
    loginAs,
  }) => {
    const { game, page } = await play(api, loginAs, { scenario: 'fair' })
    await button(page, text.act.open.fair).click()
    const deals = page.getByRole('dialog', { name: text.act.titles.fair })
    const sell = deals.getByRole('button', { name: text.act.sell('wood', 3) })
    await expect(sell).not.toHaveAttribute('aria-disabled', 'true')
    // Presses again in every frame from the moment that the new price is there.
    await sell.evaluate(
      element =>
        new Promise<void>(done => {
          const before = element.textContent
          let since = 0
          const press = () => {
            if (element.textContent !== before) {
              since ||= performance.now()
              if (performance.now() - since > 200) return done()
              ;(element as HTMLElement).click()
            }
            requestAnimationFrame(press)
          }
          ;(element as HTMLElement).click()
          press()
        })
    )
    await expect(deals).toContainText(text.panel.deals(2))
    // A press that is meant counts from the moment that the button says so: the bar behind the sheet
    // has just changed too, and that is no reason to throw it away.
    await deals.getByRole('button', { name: text.act.sell('wood', 2) }).evaluate(
      element =>
        new Promise<void>(done => {
          const press = () => {
            if (element.getAttribute('aria-disabled')) return false
            ;(element as HTMLElement).click()
            done()
            return true
          }
          if (press()) return
          const watch = new MutationObserver(() => press() && watch.disconnect())
          watch.observe(element, { attributeFilter: ['aria-disabled'] })
        })
    )
    await expect(deals).toContainText(text.panel.deals(1))
    expect(tableOf(game).coins[0]).toBe(3 + 3 + 2)
    expect(handOf(game).wood).toBe(RICH - 2)
  })
})

test('truce: nobody is promised a theft from who trails', async ({ api, loginAs }) => {
  const { page } = await play(api, loginAs, {
    scenario: 'open_road',
    variants: { truce: true },
    cards: 1,
    change: state => {
      const { hexes } = BOARD
      const settlement = (seat: number, corner: number) => {
        state.buildings[corner] = { seat, piece: 'settlement' }
      }
      // Each of these corners touches one hex only. Seat 1 has one building, and the others two.
      settlement(1, hexes[0].corners[0])
      for (const [seat, hex] of [
        [2, 1],
        [2, 2],
      ])
        settlement(seat, hexes[hex].corners[0])
      for (const [seat, hex] of [
        [3, 16],
        [3, 17],
        [0, 18],
      ])
        settlement(seat, hexes[hex].corners[3])
      settlement(0, hexes[9].corners[0])
      state.robber = 9
      giveCards(state, 1, 1)
      giveCards(state, 2, 1)
      const resume = { type: 'main', dice: [3, 4] }
      state.phase = { type: 'move_robber', turn: TURN, cause: 'seven', resume } as Prepared['phase']
    },
  })
  await page.locator('[data-target="hex-0"]').press('Enter')
  await expect(page.getByText(t.robber.move.nobody)).toBeVisible()
  await page.locator('[data-target="hex-1"]').press('Enter')
  await expect(page.getByText(t.robber.move.nobody)).toBeHidden()
  await expect(page.getByText(t.robber.move.willSteal)).toBeVisible()
})

test.describe('on the large island', () => {
  test.use({ viewport: { width: 1440, height: 900 } })

  test('6 players: two lakes, and a bridge over its river', async ({ api, loginAs }) => {
    // The river of the large board begins at corner 30 with edge 45 (CF-MILL-1).
    const { page } = await play(api, loginAs, {
      scenario: 'river_mills',
      variants: { chronicles: true },
      players: 6,
      change: state => settle(state, 30),
    })
    // The panel is low between so many plates, and what comes next is in view all the same.
    await expect(panel(page).getByText(text.panel.nextShort(''))).toBeInViewport({ ratio: 1 })
    const { board } = gamePage(page)
    await expect(board.getByText(new RegExp(text.board.lakes(2)))).toHaveCount(1)
    await (await offer(page, confirm.build, text.act.bridge)).click()
    await put(page, confirm.build, 'edge-45')
    await expect(board.locator('[data-piece="edge-45"]')).toBeAttached()
  })

  test('5 players: 2 lanterns make a point, and all five bid', async ({ api, loginAs }) => {
    const { page } = await play(api, loginAs, {
      scenario: 'lanterns',
      players: 5,
      change: bidding(5),
    })
    await expect(panel(page)).toContainText(text.panel.ofLanterns(0, 2))
    await expect(panel(page).getByRole('listitem')).toHaveCount(5)
    await button(page, text.bid.send(0)).click()
    // Nobody has cards to bid, so the caravan stays and the turn goes on.
    await expect(gamePage(page).roll).toBeVisible()
  })
})

test('the wagons leave the first workshop with the first turn, and do not hide it before', async ({
  api,
  loginAs,
}) => {
  const { game, page } = await play(api, loginAs, {
    scenario: 'workshops',
    // Nobody has any before the second settlement.
    cards: 0,
    change: state => {
      state.phase = {
        type: 'setup_settlement',
        first: 0,
        round: 1,
        active: 0,
      } as unknown as Prepared['phase']
    },
  })
  const { board } = gamePage(page)
  await expect(board.locator('[data-thing="workshop-0"]')).toBeAttached()
  await expect(board.locator('[data-thing^="wagon-"]')).toHaveCount(0)
  deal(game, state => {
    state.phase = { type: 'main', turn: TURN, dice: [2, 3], trade: NO_TRADE }
  })
  await page.reload()
  await expect(board.locator('[data-thing^="wagon-"]')).toHaveCount(4)
})

test('a full wagon is told to deliver', async ({ api, loginAs }) => {
  const { page } = await play(api, loginAs, {
    scenario: 'workshops',
    change: ({ expansion: { table } }) => {
      const all = [...table.open, ...table.closed].filter(order => order.destination !== 0)
      table.wagons[0].load = all.slice(0, 2)
      table.open = all.slice(2, 5)
      table.closed = all.slice(5) as Table['closed']
    },
  })
  await button(page, text.act.open.workshops).click()
  const sheet = page.getByRole('dialog', { name: text.act.titles.workshops })
  await expect(sheet).toContainText(text.act.wagonFull)
})

test('with the truce alone, the strip of a phone has a name', async ({ api, loginAs }) => {
  const { page } = await play(api, loginAs, { scenario: 'open_road', variants: { truce: true } })
  await page.setViewportSize({ width: 390, height: 844 })
  await expect(strip(page).getByText(text.scenarios.open_road.name)).toBeVisible()
})

test('a low window tells the guide how many steps are left', async ({ api, loginAs }) => {
  const { page } = await play(api, loginAs, {
    scenario: 'lanterns',
    change: state => {
      state.phase = phaseOf({ type: 'march', guide: 0, steps: 2, used: [] })
      state.expansion.table.guide = 0
    },
  })
  await page.setViewportSize({ width: 844, height: 390 })
  await expect(page.getByText(text.place.leadLeft(2))).toBeVisible()
})

/** The first hex that touches a settlement of the free settlers and none of a player. */
const beside = (state: State, seat: number) =>
  BOARD.hexes.findIndex(
    ({ corners }, hex) =>
      hex !== state.robber && corners.some(corner => state.buildings[corner]?.seat === seat)
  )

test.describe('the robber beside the free settlers, who are nobody', () => {
  test.use({ viewport: { width: 390, height: 844 } })

  for (const cause of ['seven', 'knight'] as const) {
    test(`aimed there after a ${cause}, the game goes on and nobody is named`, async ({
      api,
      loginAs,
    }) => {
      const { game, page } = await play(api, loginAs, {
        scenario: 'duel',
        cards: 1,
        change: state => {
          if (cause === 'seven') {
            const resume = { type: 'main', dice: [3, 4] }
            state.phase = { type: 'move_robber', turn: TURN, cause, resume } as Prepared['phase']
          } else {
            draw(state, 'knight', 1)
            state.players[0].development.knight = 1
          }
        },
      })
      if (cause === 'knight') {
        await button(page, t.game.screen.actions.cards(1)).click()
        await button(page, t.hand.development.playNamed('knight')).click()
        await page
          .getByRole('dialog', { name: t.hand.play.title('knight') })
          .getByRole('button', { name: t.hand.development.play })
          .click()
      }
      const { board, places, placePiece } = gamePage(page)
      await expect(places.first()).toBeVisible()
      const hex = beside(readState(game), 2)
      await page.locator(`[data-target="hex-${hex}"]`).press('Enter')
      await expect(page.getByText(t.robber.move.nobody)).toBeVisible()
      await expect(board).toBeVisible()
      await placePiece.click()
      await expect.poll(() => readState(game).robber).toBe(hex)
    })
  }
})

test('a whole game can be seen again, with its panel, to the win', async ({ api, loginAs }) => {
  const ana = await registerUser(api)
  const variants = { chronicles: true, truce: false, harbour_guild: true }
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
  const variants = { chronicles: true, truce: false, harbour_guild: false }
  const expansion = { type: 'caravanas', scenario: 'coast_fires', variants } as const
  const room = await createRoom(api, ana, { expansion })
  const page = await loginAs(ana)
  await page.goto(`/sala/${room.room_id}`)
  await button(page, t.room.settings.expansion.guide).click()
  const guide = page.getByRole('dialog', { name: text.name })
  for (const rule of text.scenarios.coast_fires.help) await expect(guide).toContainText(rule)
  await expect(guide).toContainText(text.chronicle.pilgrims.about)
  const luis = await registerUser(api)
  await joinRoom(api, luis, room.code)
  const friend = await loginAs(luis)
  await friend.goto(`/sala/${room.room_id}`)
  const chosen = text.summary(text.scenarios.coast_fires.name, [text.variants.chronicles.name])
  await expect(friend.getByText(`${text.name}: ${chosen}`)).toBeVisible()
})
