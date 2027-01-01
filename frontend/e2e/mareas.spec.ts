/**
 * Mareas on the screen. First each scenario beside the contract's own views, then every kind of move,
 * made by a person on the real server. Dice and cards decide when a move is possible, so the state of
 * those games is prepared in the database: `deal` of support/game-state.ts. The server and its engine
 * judge every move. How a piece is placed, on both boards: expansion-pieces.spec.ts.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import type { ReplayPage, ReplayStep } from '../src/types/finished-game'
import {
  authHeaders,
  createGuest,
  expect,
  gamePage,
  registerUser,
  startGame,
  storeFinishedGame,
  test,
  type APIRequestContext,
  type Page,
  type TestUser,
} from './fixtures'
import { frameOf } from './support/frame'
import { deal, draw, giveCards, readState, type State } from './support/game-state'

const text = t.mareas
type Scenario = keyof typeof text.scenarios
const SCENARIOS = Object.keys(text.scenarios) as Scenario[]

const button = (page: Page, name: string | RegExp) =>
  page.getByRole('button', { name, exact: typeof name === 'string' })
const help = (page: Page) => button(page, t.game.screen.guide(text.name))
const sheetOf = (page: Page) => page.getByRole('dialog', { name: text.name })
const thing = (page: Page, name: string) =>
  gamePage(page).board.locator(`[data-piece="${name}"], [data-thing="${name}"]`)

interface Light {
  hex: number
  seat: number | null
}
interface Mareas {
  scene: {
    type: Scenario
    lights: Light[]
    crag: number
    left: number
    hits: number[]
    rammed: boolean
    lifted: number[]
  }
  ships: (number | null)[]
  corsair: number
  flags: { corner: number; seat: number }[]
  hidden: { hex: number; content: { type: string } }[]
}
type Prepared = Omit<State, 'board'> & {
  config: { colours: (keyof typeof t.status.player.colour)[] }
  expansion: Mareas
  board: { hexes: { type: string; number?: number }[] }
  roads: (number | null)[]
}

const contracts = fileURLToPath(new URL('../../contracts', import.meta.url))
const read = (path: string) => JSON.parse(readFileSync(`${contracts}/${path}.json`, 'utf8'))

/** The board of 3 and 4 players. */
const FRAME = frameOf(read('board').frames.mareas_small)

test.describe('each scenario says what its view says', () => {
  const message = (name: string, changes = {}) => ({
    type: 'message',
    message: { ...read(`examples/socket/ServerMessage/${name}`), ...changes },
  })

  async function show(page: Page, scenario: Scenario) {
    const view = read(`examples/engine/View/mareas_${scenario}.owner`)
    const { game_id, players } = message('seat_snapshot').message
    const snapshot = { view, players: players.slice(0, view.public.players.length), recent: [] }
    const script = [
      { type: 'token', token: 'one' },
      { type: 'follow', target: { type: 'game', game_id } },
      { type: 'opened' },
      message('welcome'),
      message('seat_snapshot', snapshot),
    ]
    await page.goto('/dev/partida')
    await page.getByLabel(t.connection.dev.script).fill(JSON.stringify(script))
    await button(page, t.connection.dev.show).click()
    await expect(gamePage(page).board).toBeVisible()
    return view.public as { expansion: Mareas; players: object[] }
  }

  for (const scenario of SCENARIOS) {
    test(`${scenario}: on a wide table, on a phone, and in the help`, async ({ page }) => {
      await page.setViewportSize({ width: 1440, height: 900 })
      const { expansion, players } = await show(page, scenario)
      const { board } = gamePage(page)
      // The pictures of the board, and the same in words.
      const { ships, flags, scene } = expansion
      const built = ships.filter(seat => seat !== null).length
      await expect(board.locator('[data-piece^="ship-"]')).toHaveCount(built)
      await expect(board.locator('[data-thing^="flag-"]')).toHaveCount(flags.length)
      await expect(thing(page, 'corsair')).toHaveCount(1)
      const { name, about, goal } = text.scenarios[scenario]
      await expect(board).toContainText(text.board.title(name))
      if (scenario === 'penon')
        await expect(board).toContainText(text.board.crag(scene.left, '').trimEnd())

      await page.setViewportSize({ width: 390, height: 844 })
      await help(page).click()
      const sheet = sheetOf(page)
      await expect(sheet.getByRole('heading', { name, exact: true })).toBeVisible()
      for (const words of [about, goal]) await expect(sheet).toContainText(words)
      for (const { rule } of text.guide.list) await expect(sheet).toContainText(rule)
      await expect(sheet.getByText(/ por usar$/)).toHaveCount(players.length)
      const width = await page.evaluate(() => document.documentElement.scrollWidth)
      expect(width).toBeLessThanOrEqual(390)
    })
  }
})

// ---------------------------------------------------------------------------------------------------

const bought = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
const TURN = { number: 4, first: 0, active: 0, development_played: false, bought }
const MAIN = {
  type: 'main',
  turn: TURN,
  dice: [2, 3],
  trade: { offer: null, proposals: [] },
}
type LoginAs = (user: TestUser) => Promise<Page>

/** The first of three people, with no bots: they would think about the state that this one replaces. */
async function play(
  api: APIRequestContext,
  loginAs: LoginAs,
  scenario: Scenario,
  change: (state: Prepared) => void
) {
  const user = await registerUser(api)
  const others = await Promise.all([createGuest(api), createGuest(api)])
  const game = await startGame(api, [user, ...others], 'variable', {
    expansion: { type: 'mareas', scenario },
  })
  deal(game, state => {
    state.phase = MAIN
    change(state as unknown as Prepared)
  })
  const page = await loginAs(user)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto(`/partida/${game}`)
  await expect(gamePage(page).board).toBeVisible()
  return { game, page, state: () => readState(game) as unknown as Prepared }
}

const home = (seat: number, piece: 'settlement' | 'city' = 'settlement') => ({ seat, piece })
const settle = (state: Prepared, corner: number, seat: number) => {
  state.buildings[corner] = home(seat)
}
/** Hexes of open sea: nothing but water on every side. */
const openSea = ({ board, expansion }: Prepared) =>
  FRAME.hexes.flatMap(({ edges, corners }, hex) =>
    board.hexes[hex].type === 'sea' &&
    hex !== expansion.corsair &&
    edges.length === 6 &&
    !FRAME.hexes.some(
      (other, id) =>
        board.hexes[id].type !== 'sea' && other.corners.some(one => corners.includes(one))
    )
      ? [hex]
      : []
  )
/** What a screen reader says of each place that is offered now. */
const namesOf = (page: Page) =>
  gamePage(page).places.evaluateAll(all => all.map(one => one.getAttribute('aria-label') ?? ''))
/** A place of the board that is offered now: `edge-12`. */
const place = (page: Page, key: string) => page.locator(`[data-target="${key}"]`)

test.describe('a person at a table of three, on a phone', () => {
  test.use({ viewport: { width: 390, height: 844 } })

  test('a ship leaves its place and goes to another', async ({ api, loginAs }) => {
    let origin = -1
    const { page, state } = await play(api, loginAs, 'dos_orillas', prepared => {
      const [hex] = openSea(prepared)
      const [first, second] = FRAME.hexes[hex].edges
      origin = second
      const shared = FRAME.edges[first].find(one => FRAME.edges[second].includes(one))!
      settle(prepared, FRAME.edges[first].find(one => one !== shared)!, 0)
      prepared.expansion.ships[first] = 0
      prepared.expansion.ships[second] = 0
      giveCards(prepared, 0, 0)
    })
    const move = text.pieces['ship-from']
    const start = button(page, t.hand.buy.offerNamed(move.confirm, move.name))
    await button(page, t.game.screen.actions.build).click()
    await start.click()
    await expect(gamePage(page).asks(move.ask)).toBeVisible()
    // Choosing the ship needs no confirmation: its new places come at once, and Escape goes back.
    await place(page, `edge-${origin}`).press('Enter')
    await expect(gamePage(page).asks(text.pieces['ship-to'].ask)).toBeVisible()
    // The keys belong to the panel for as long as it is there.
    await expect(page.locator('[role="dialog"]')).toHaveCount(0)
    await page.keyboard.press('Escape')
    await place(page, `edge-${origin}`).press('Enter')
    await expect(gamePage(page).asks(text.pieces['ship-to'].ask)).toBeVisible()
    const atSea = (await namesOf(page)).filter(name => name.includes(' en el mar, '))
    expect(atSea.length).toBeGreaterThan(2)
    expect(new Set(atSea).size).toBe(atSea.length)
    await gamePage(page).places.first().press('Enter')
    await button(page, t.placing.here(text.pieces['ship-to'].confirm)).click()
    await expect(thing(page, `ship-${origin}`)).toHaveCount(0)
    const { ships } = state().expansion
    expect(ships.filter(seat => seat === 0)).toHaveLength(2)
    expect(ships[origin]).toBeNull()
  })

  test('the corsair goes in place of the robber, and captures one of two ships', async ({
    api,
    loginAs,
  }) => {
    let hex = -1
    let edges: number[] = []
    let colours: (keyof typeof t.status.player.colour)[] = []
    const { page, state } = await play(api, loginAs, 'dos_orillas', prepared => {
      ;[hex] = openSea(prepared)
      ;({ edges } = FRAME.hexes[hex])
      colours = prepared.config.colours
      prepared.expansion.ships[edges[0]] = 1
      prepared.expansion.ships[edges[3]] = 2
      giveCards(prepared, 0, 0)
      giveCards(prepared, 1, 1)
      prepared.phase = {
        type: 'move_robber',
        turn: TURN,
        cause: 'seven',
        resume: { type: 'main', dice: [3, 4] },
      } as State['phase']
    })
    await button(page, text.pieces.corsair.swap).click()
    await expect(gamePage(page).asks(text.pieces.corsair.ask)).toBeVisible()
    // Nothing on the screen still asks for the robber.
    await expect(page.getByText(t.robber.move.ask('seven'))).toHaveCount(0)
    // To take a trial back is not to change one's mind about who goes.
    await gamePage(page).places.first().press('Enter')
    await page.keyboard.press('Escape')
    await expect(gamePage(page).asks(text.pieces.corsair.ask)).toBeVisible()
    // Every hex of the sea has a name of its own.
    const names = await namesOf(page)
    expect(names.length).toBeGreaterThan(10)
    expect(new Set(names).size).toBe(names.length)
    await place(page, `hex-${hex}`).press('Enter')
    await button(page, t.placing.here(text.pieces.corsair.confirm)).click()
    // Only the two ships are offered.
    await expect(gamePage(page).asks(text.pieces.capture.ask)).toBeVisible()
    await expect(gamePage(page).places).toHaveCount(2)
    // Each says whose it is, for who does not see the colours.
    const ships = (await namesOf(page)).map(name => name.split('. ')[0])
    const owners = [1, 2].map(seat =>
      text.pieces.capture.ofColour(t.status.player.colour[colours[seat]])
    )
    expect(ships.sort()).toEqual(owners.sort())
    // The roll that sent the corsair is still on the table. A phone has no room for it here.
    await page.setViewportSize({ width: 1440, height: 900 })
    const roll = { name: t.design.parts.dice(3, 4), exact: true }
    await expect(page.getByRole('img', roll).filter({ visible: true })).toHaveCount(1)
    await page.setViewportSize({ width: 390, height: 844 })
    await place(page, `edge-${edges[3]}`).press('Enter')
    await button(page, t.placing.here(text.pieces.capture.confirm)).click()
    await expect(thing(page, `ship-${edges[3]}`)).toHaveCount(0)
    await expect(thing(page, `ship-${edges[0]}`)).toHaveCount(1)
    await expect.poll(() => state().phase.type).toBe('main')
    const { expansion, players } = state()
    expect([expansion.corsair, expansion.ships[edges[3]]]).toEqual([hex, null])
    // The log says where it went.
    const { row, column } = FRAME.places[hex]
    await button(page, t.game.screen.tableTalk).click()
    await expect(page.getByRole('region', { name: t.status.log.title })).toContainText(
      `${t.terms.corsair.the} a la fila ${row}, hexágono ${column}.`
    )
    // Nobody lost a card.
    expect(Object.values(players[1].resources).reduce((sum, count) => sum + count, 0)).toBe(5)
  })

  test('the robber can tell every fair from the others, and free pieces go one by one', async ({
    api,
    loginAs,
  }) => {
    const resume = { type: 'main', dice: [3, 4] }
    const { game, page } = await play(api, loginAs, 'ferias', prepared => {
      prepared.phase = { type: 'move_robber', turn: TURN, cause: 'seven', resume } as State['phase']
    })
    await expect(gamePage(page).places.first()).toBeVisible()
    const fairs = (await namesOf(page)).filter(name => name.includes(t.terms.fair.one))
    expect(fairs).toHaveLength(5)
    expect(new Set(fairs).size).toBe(5)
    // The log says which one it closed.
    const second = gamePage(page).places.and(page.getByRole('button', { name: fairs[1] }))
    await second.press('Enter')
    await button(page, t.placing.confirmHere.robber).click()
    await expect.poll(() => readState(game).phase.type).toBe('main')
    await button(page, t.game.screen.tableTalk).click()
    await expect(page.getByRole('region', { name: t.status.log.title })).toContainText(
      `${t.terms.robber.the} al ${fairs[1]}.`
    )

    // A road and a ship may both go now: the bar asks for one, and not for two roads.
    deal(game, state => {
      const prepared = state as unknown as Prepared
      const coast = FRAME.edges.findIndex(ends => {
        const sides = FRAME.hexes.flatMap(({ corners }, hex) =>
          ends.every(end => corners.includes(end)) ? [prepared.board.hexes[hex].type] : []
        )
        return sides.includes('sea') && sides.some(type => type !== 'sea' && type !== 'fair')
      })
      settle(prepared, FRAME.edges[coast][0], 0)
      state.phase = { type: 'road_building', turn: TURN, remaining: 2, resume } as State['phase']
    })
    await page.reload()
    await expect(gamePage(page).asks(t.placing.ask.freeRoads(1))).toBeVisible()
    await button(page, text.pieces['free-ship'].swap).click()
    await expect(gamePage(page).asks(text.pieces['free-ship'].ask)).toBeVisible()
  })

  test('at a fair two cards buy any other one', async ({ api, loginAs }) => {
    const { page, state } = await play(api, loginAs, 'ferias', prepared => {
      const fair = prepared.board.hexes.findIndex(({ type }) => type === 'fair')
      settle(prepared, FRAME.hexes[fair].corners[0], 0)
      giveCards(prepared, 0, 2)
    })
    await button(page, t.game.screen.actions.trade).click()
    await page.getByRole('tab', { name: t.trade.tabs.supply, exact: true }).click()
    const option = (group: string, index: number) =>
      page
        .locator('label')
        .filter({ has: page.locator(`input[name="${group}"]`) })
        .nth(index)
    await option('supply-give', 0).click()
    await option('supply-get', 4).click()
    await button(page, t.trade.supply.swapFor({ wood: 2 }, { ore: 1 })).click()
    await expect.poll(() => state().players[0].resources.ore).toBe(3)
    expect(state().players[0].resources.wood).toBe(0)
  })

  test('a free road may be a ship, and it lifts the fog', async ({ api, loginAs }) => {
    let edge = -1
    let fog = -1
    const { page, state } = await play(api, loginAs, 'bruma', prepared => {
      // A corner of the sea next to fog, one ship away from a settlement.
      const covered = (corners: number[]) =>
        prepared.expansion.hidden.filter(({ hex }) =>
          FRAME.hexes[hex].corners.some(one => corners.includes(one))
        )
      edge = FRAME.edges.findIndex(way => {
        const [from, to] = way
        const sea = FRAME.hexes.filter(
          (hex, id) =>
            prepared.board.hexes[id].type === 'sea' &&
            hex.corners.includes(from) &&
            hex.corners.includes(to)
        )
        return sea.length > 0 && covered(way).length === 1
      })
      const way = FRAME.edges[edge]
      fog = covered(way)[0].hex
      const start = way.find(one => !FRAME.hexes[fog].corners.includes(one))
      if (start === undefined) throw new Error('both ends touch the fog')
      settle(prepared, start, 0)
      // All 15 roads are used, none beside another: only ships are left.
      const taken = new Set(way)
      let left = 15
      prepared.roads = FRAME.edges.map(ends => {
        const isInland = FRAME.hexes.filter(
          ({ corners }, id) =>
            ends.every(end => corners.includes(end)) &&
            !['sea', 'fog'].includes(prepared.board.hexes[id].type)
        )
        if (left === 0 || isInland.length === 0 || ends.some(end => taken.has(end))) return null
        ends.forEach(end => taken.add(end))
        left--
        return 0
      })
      draw(prepared, 'road_building', 1)
      prepared.players[0].development.road_building = 1
      giveCards(prepared, 0, 0)
    })
    const card = t.hand.development.playNamed('road_building')
    await button(page, t.game.screen.actions.cards(1)).click()
    await button(page, card).click()
    await page
      .getByRole('dialog', { name: t.hand.play.title('road_building') })
      .getByRole('button', { name: card })
      .click()
    // Where no road can go, the page asks for the ship at once, and says that another may follow.
    await expect(gamePage(page).asks(text.pieces['free-ship'].ask)).toBeVisible()
    await expect(button(page, text.pieces['free-ship'].swap)).toHaveCount(0)
    // For the eye: the voice for a screen reader may be saying the same just then.
    const toRead = page.locator(':not([data-testid=aloud] *)').filter({ visible: true })
    const says = (words: string) => expect(toRead.and(page.getByText(words))).toHaveCount(1)
    await says(t.placing.hint.freePieces(2))
    await says(t.status.turn.mine.free_pieces[2])
    await place(page, `edge-${edge}`).press('Enter')
    await button(page, t.placing.here(text.pieces['free-ship'].confirm)).click()
    await expect(thing(page, `ship-${edge}`)).toHaveCount(1)
    await expect.poll(() => state().board.hexes[fog].type).not.toBe('fog')
    expect(state().expansion.scene.lifted[0]).toBe(1)
  })

  test('the crag falls by the last ship, and the corsair stays', async ({ api, loginAs }) => {
    let edge = -1
    const { page, state } = await play(api, loginAs, 'penon', prepared => {
      const { scene, ships } = prepared.expansion
      ;[edge] = FRAME.hexes[scene.crag].edges
      ships[edge] = 0
      scene.hits = [scene.left - 1, 0, 0]
      scene.left = 1
      giveCards(prepared, 0, 1)
    })
    const { ram } = text.pieces
    await expect(thing(page, 'corsair')).toHaveCount(1)
    await button(page, t.game.screen.actions.build).click()
    await button(page, t.hand.buy.offerNamed(ram.confirm, ram.name)).click()
    await place(page, `edge-${edge}`).press('Enter')
    await button(page, t.placing.here(ram.confirm)).click()
    await expect(thing(page, `ship-${edge}`)).toHaveCount(0)
    await expect(thing(page, 'corsair')).toHaveCount(1)
    const { expansion, players } = state()
    const { scene, ships } = expansion
    expect({ left: scene.left, ship: ships[edge] }).toEqual({ left: 0, ship: null })
    expect(players[0].resources).toMatchObject({ wood: 1, ore: 0 })
    await help(page).click()
    await expect(sheetOf(page)).toContainText(text.guide.crag(0))
  })

  test('a flag goes from who raised it to who has more there', async ({ api, loginAs }) => {
    let mine = -1
    let theirs = -1
    const { page, state } = await play(api, loginAs, 'dos_orillas', prepared => {
      // The last hex of land is on the far shore. Two of its corners are far enough from each other.
      const { hexes } = prepared.board
      const there = hexes.reduce((last, { type }, hex) => (type === 'sea' ? last : hex), 0)
      ;[theirs, , , mine] = FRAME.hexes[there].corners
      settle(prepared, theirs, 1)
      settle(prepared, mine, 0)
      prepared.expansion.flags = [{ corner: theirs, seat: 1 }]
      giveCards(prepared, 0, 3)
    })
    await expect(thing(page, `flag-${theirs}`)).toHaveCount(1)
    await button(page, t.game.screen.actions.build).click()
    await button(page, t.hand.buy.actionNamed('city')).click()
    await place(page, `corner-${mine}`).press('Enter')
    await button(page, t.placing.confirmHere.city).click()
    await expect(thing(page, `flag-${mine}`)).toHaveCount(1)
    await expect(thing(page, `flag-${theirs}`)).toHaveCount(0)
    expect(state().expansion.flags).toEqual([{ corner: mine, seat: 0 }])
  })
})

test('the replay shows the board of the game, and its help', async ({ api, loginAs }) => {
  const ana = await registerUser(api)
  const expansion = { type: 'mareas', scenario: 'collar' } as const
  const game = await storeFinishedGame(api, [ana, null, null], { expansion })
  const page = await loginAs(ana)
  await page.setViewportSize({ width: 1440, height: 900 })
  // The page of the sea comes with the rest of the board, and nobody asks for that of the base game.
  const pages = new Set<string>()
  page.on('request', request => {
    const file = /\/(page[a-z_]*)-[12]x/.exec(request.url())
    if (file) pages.add(file[1])
  })
  await page.goto(`/partida/${game}/repeticion`)
  await expect(thing(page, 'corsair')).toHaveCount(1)
  await help(page).click()
  const { name, goal } = text.scenarios.collar
  await expect(sheetOf(page).getByRole('heading', { name, exact: true })).toBeVisible()
  await expect(sheetOf(page)).toContainText(goal)
  expect([...pages]).toEqual(['page_mareas_small'])
})

test('the replay marks the crag where it is rammed, and helps on a phone too', async ({
  api,
  loginAs,
}) => {
  const ana = await registerUser(api)
  const expansion = { type: 'mareas', scenario: 'penon' } as const
  const game = await storeFinishedGame(api, [ana, null, null], { expansion })
  const steps: ReplayStep[] = []
  for (let last = 0; steps.length <= last; ) {
    const path = `/games/${game}/replay?from_seq=${steps.length}`
    const page = (await (await api.get(path, { headers: authHeaders(ana) })).json()) as ReplayPage
    steps.push(...page.steps)
    last = page.last_seq
  }
  const isStrike = ({ events }: ReplayStep) =>
    events.some(
      event => event.type === 'expansion' && JSON.stringify(event).includes('crag_rammed')
    )
  const struck = steps.find(isStrike)
  if (!struck) throw new Error('nobody rammed the crag in this game')
  const turnOf = ({ view: { public: view } }: ReplayStep) =>
    'turn' in view.phase ? view.phase.turn.number : 0
  const turn = turnOf(struck)
  const first = steps.find(step => turnOf(step) === turn)!

  const page = await loginAs(ana)
  await page.goto(`/partida/${game}/repeticion?turno=${turn}`)
  const next = button(page, t.end.replay.nextMove)
  await expect(next).toBeVisible()
  for (let seq = first.seq; seq < struck.seq; seq++) await next.click()
  const { scene } = struck.view.public.expansion as unknown as Mareas
  await expect(page.locator(`[data-change="hex-${scene.crag}"]`)).toHaveCount(1)

  await page.setViewportSize({ width: 390, height: 844 })
  await help(page).click()
  await expect(sheetOf(page)).toContainText(text.scenarios.penon.goal)
})
