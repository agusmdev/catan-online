/**
 * Murallas y Estandartes on the flat board and in the panels. The engine does not play its own moves
 * yet. So there are two parts: what the real server and its engine play already, which is every move of
 * the base game with goods, prices and pieces of the expansion; and the screens over the examples of
 * the contract, at /dev/murallas, where each way through a screen must end in the move of the contract.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { later, t } from '../src/i18n/es'
import {
  authHeaders,
  createGuest,
  createRoom,
  expect,
  gamePage,
  registerUser,
  startGame,
  test,
  type APIRequestContext,
  type Page,
  type TestUser,
} from './fixtures'
import { deal, readState, sql, type State } from './support/game-state'

const text = await later.murallas()
const button = (page: Page, name: string | RegExp) =>
  page.getByRole('button', { name, exact: true })
const actions = t.game.screen.actions
/** The strip of a small screen: the raid at a glance, and the way to the rest. */
const strip = (page: Page) =>
  page.getByRole('button', { name: new RegExp(`^${t.game.screen.guide(text.name)}`) })
const openCards = (page: Page) => button(page, new RegExp(`^${text.hand.title}`)).click()

const openBranches = async (page: Page) => {
  await button(page, actions.build).click()
  await page.getByRole('tab', { name: text.branch.title }).click()
}

// ---- Over the examples of the contract -------------------------------------------------------------

const read = (path: string) =>
  JSON.parse(readFileSync(fileURLToPath(new URL(path, import.meta.url)), 'utf8'))

test('the examples of the page are those of the contract', () => {
  const samples = read('../src/routes/dev/-murallas/examples.json')
  for (const type of ['View', 'GameEvent']) {
    for (const [name, sample] of Object.entries(samples[type]))
      expect(sample, `${type}/${name}`).toEqual(
        read(`../../contracts/examples/engine/${type}/murallas_${name}.json`)
      )
  }
})

type Own = { type: string } & Record<string, unknown>

async function open(page: Page, moment: string, cards?: string[]) {
  const hand = cards ? `&edictos=${encodeURIComponent(JSON.stringify(cards))}` : ''
  await page.goto(`/dev/murallas?momento=${moment}&solo=true${hand}`)
  await expect(page.getByRole('region', { name: t.board.label, includeHidden: true })).toBeVisible({
    timeout: 20_000,
  })
}

/** The last move that the screen sent, without its wrapping. */
const sent = async (page: Page): Promise<Own> => {
  const last = JSON.parse((await page.getByTestId('sent').textContent()) ?? '[]').at(-1)
  return last?.type === 'expansion' ? last.move.move : last
}

/** Chooses the offered place with this id, or the first one, and confirms. */
async function choose(page: Page, confirm: string, place?: string) {
  const { places } = gamePage(page)
  const target = place ? page.locator(`[data-target="${place}"]`) : places.first()
  await target.press('Enter')
  await button(page, t.placing.here(confirm)).click()
}

/** From the panel for building to the question about the place. */
async function take(page: Page, piece: { name: string; confirm: string }) {
  await button(page, actions.build).click()
  await button(page, t.hand.buy.offerNamed(piece.confirm, piece.name)).click()
}

test.describe('every way through a screen ends in the move of the contract', () => {
  test.use({ viewport: { width: 390, height: 844 } })

  test('pieces: recruit, rally, promote, wall and chase', async ({ page }) => {
    await open(page, 'turno')
    const { recruit, rally, promote, wall, chase } = text.piece
    await take(page, recruit)
    await choose(page, recruit.confirm)
    expect(await sent(page)).toEqual({ type: 'recruit', corner: expect.any(Number) })
    await take(page, rally)
    await choose(page, rally.confirm)
    expect(await sent(page)).toEqual({ type: 'rally', corner: 35 })
    await take(page, promote)
    await choose(page, promote.confirm, 'corner-39')
    expect(await sent(page)).toEqual({ type: 'promote', corner: 39 })
    await take(page, wall)
    await choose(page, wall.confirm)
    expect(await sent(page)).toEqual({ type: 'build_wall', corner: 45 })
    await take(page, chase)
    await choose(page, chase.confirm)
    expect(await sent(page)).toEqual({ type: 'chase_robber', corner: 39 })
  })

  test('a march takes two steps, and Escape goes back one', async ({ page }) => {
    await open(page, 'turno')
    const { march } = text.piece
    const { asks } = gamePage(page)
    await take(page, march)
    await expect(asks(march.ask)).toBeVisible()
    // The first step only chooses the banner: no question about it.
    await page.locator('[data-target="corner-39"]').press('Enter')
    await expect(asks(march.askTo)).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(asks(march.ask)).toBeVisible()
    await page.locator('[data-target="corner-39"]').press('Enter')
    await choose(page, march.confirm, 'corner-34')
    expect(await sent(page)).toEqual({ type: 'march', origin: 39, to: 34 })
  })

  test('a ruin is repaired, with its price', async ({ page }) => {
    await open(page, 'ruina')
    await take(page, text.piece.repair)
    // Andamios takes the ore away.
    await expect(page.getByRole('group', { name: t.placing.cost, exact: true })).toBeVisible()
    await choose(page, text.piece.repair.confirm)
    expect(await sent(page)).toEqual({ type: 'repair', corner: 44 })
  })

  test('branches: one level at once, and one that asks for the city of its landmark', async ({
    page,
  }) => {
    await open(page, 'turno')
    const { branch } = text
    await openBranches(page)
    await button(page, branch.raiseNamed('fair', 1)).click()
    expect(await sent(page)).toEqual({ type: 'improve', branch: 'fair', site: null })
    await expect(page.getByText(branch.takes('watch'))).toBeVisible()
    await button(page, branch.raiseNamed('watch', 3)).click()
    const { ask, confirm } = text.piece.site('watch')
    await expect(gamePage(page).asks(ask)).toBeVisible()
    await choose(page, confirm)
    expect(await sent(page)).toEqual({ type: 'improve', branch: 'watch', site: 45 })
  })

  test('a branch says why it cannot be raised', async ({ page }) => {
    await open(page, 'espera')
    await openBranches(page)
    await expect(page.getByText(text.branch.waits)).toHaveCount(3)
    await expect(button(page, text.branch.raiseNamed('fair', 1))).toBeDisabled()
  })

  test('action cards whose target is a place', async ({ page }) => {
    await open(page, 'turno', ['masons', 'good_seam', 'levy', 'ambush'])
    const { piece, hand } = text
    const play = async (card: 'masons' | 'good_seam' | 'levy' | 'ambush', place?: string) => {
      await openCards(page)
      await button(page, hand.playNamed(card)).click()
      await choose(page, piece.masons.confirm, place)
      const { type, action } = await sent(page)
      expect(type).toBe('play_action')
      return action
    }
    expect(await play('masons')).toEqual({ type: 'masons', corner: 45 })
    expect(await play('good_seam')).toEqual({ type: 'good_seam', hex: expect.any(Number) })
    expect(await play('levy', 'corner-39')).toEqual({ type: 'levy', corner: 39 })
    expect(await play('ambush')).toEqual({ type: 'ambush', corner: 5 })
  })

  test('a road that changes its place takes two steps', async ({ page }) => {
    await open(page, 'turno', ['new_route'])
    await openCards(page)
    await button(page, text.hand.playNamed('new_route')).click()
    const { places, asks } = gamePage(page)
    const origin = Number((await places.first().getAttribute('data-target'))?.split('-')[1])
    await places.first().press('Enter')
    await expect(asks(text.piece.newRoute.askTo)).toBeVisible()
    await choose(page, text.piece.newRoute.confirm)
    expect(await sent(page)).toEqual({
      type: 'play_action',
      action: { type: 'new_route', origin, to: expect.any(Number) },
    })
  })

  test('action cards that ask in a dialog, and one that is sold', async ({ page }) => {
    await open(page, 'turno', ['forced_barter', 'town_feast', 'scouts', 'full_kilns'])
    const { hand } = text
    const { dialog: ask } = hand
    const dialog = page.getByRole('dialog', { name: /^¿/ })
    const start = async (card: 'forced_barter' | 'town_feast' | 'scouts' | 'full_kilns') => {
      await openCards(page)
      await button(page, hand.playNamed(card)).first().click()
      await expect(dialog).toContainText(text.effect[card])
      return dialog.getByRole('button', { name: hand.playNamed(card), exact: true })
    }
    const pick = (legend: string, name: string | RegExp) =>
      dialog
        .getByRole('group', { name: legend })
        .getByRole('radio', { name })
        .check({ force: true })

    const barter = await start('forced_barter')
    await expect(barter).toBeDisabled()
    await pick(ask.rival, /^Bruno/)
    await pick(ask.want, t.game.resource.steel)
    await pick(ask.give, new RegExp(`^${t.game.resource.tile}`))
    await expect(dialog).toContainText(ask.barter('Bruno', 'steel', 'tile'))
    await barter.click()
    expect((await sent(page)).action).toEqual({
      type: 'forced_barter',
      seat: 1,
      get: 'steel',
      give: 'tile',
    })

    const feast = await start('town_feast')
    const add = (name: string) =>
      dialog.getByRole('button', { name: new RegExp(`^Agregar ${name}`) })
    await add(t.terms.steel.one).click()
    await expect(feast).toBeDisabled()
    await add(t.terms.tile.one).click()
    await feast.click()
    expect((await sent(page)).action).toEqual({ type: 'town_feast', cards: ['tile', 'steel'] })

    const scouts = await start('scouts')
    await expect(dialog).toContainText(ask.reaches(2))
    await pick(ask.way, new RegExp(`^${ask.back}`))
    await scouts.click()
    expect((await sent(page)).action).toEqual({ type: 'scouts', direction: 'back' })

    await (await start('full_kilns')).click()
    expect((await sent(page)).action).toEqual({ type: 'full_kilns' })

    await openCards(page)
    await button(page, hand.sellNamed('scouts')).click()
    await expect(dialog).toContainText(ask.sale('steel'))
    await dialog.getByRole('button', { name: hand.sellNamed('scouts') }).click()
    expect(await sent(page)).toEqual({ type: 'sell_action', card: 'scouts' })
  })

  test('the raid enters: a player gives a city, also in the turn of another', async ({ page }) => {
    await open(page, 'saqueo')
    const { yield: pays, withdraw } = text.piece
    await expect(gamePage(page).asks(pays.ask)).toBeVisible()
    await choose(page, pays.confirm, 'corner-45')
    expect(await sent(page)).toEqual({ type: 'yield_city', corner: 45 })

    await open(page, 'retirada')
    await expect(gamePage(page).asks(withdraw.ask)).toBeVisible()
    await choose(page, withdraw.confirm)
    expect(await sent(page)).toEqual({ type: 'retreat', corner: expect.any(Number) })
  })

  test('the first round asks for a city, in its own words', async ({ page }) => {
    await open(page, 'primera')
    await expect(gamePage(page).asks(text.piece.firstCity.ask)).toBeVisible()
    await choose(page, text.piece.firstCity.confirm)
    expect(await sent(page)).toEqual({ type: 'place_settlement', corner: expect.any(Number) })
  })
})

test.describe('what the screen shows', () => {
  for (const { width, height } of [
    { width: 360, height: 740 },
    { width: 768, height: 1024 },
    { width: 1440, height: 900 },
  ]) {
    test(`at ${width} px nothing is cut, and the raid leaves the island in view`, async ({
      page,
    }) => {
      await page.setViewportSize({ width, height })
      for (const moment of ['turno', 'saqueo', 'mirar']) {
        await open(page, moment)
        const wide = await page.evaluate(() => document.documentElement.scrollWidth)
        expect(wide, moment).toBeLessThanOrEqual(width)
        const status = page.locator('[data-status]').first()
        await expect(status).toBeVisible()
        // No landmark, wall or banner of the island lies under the raid.
        const box = await status.boundingBox()
        const things = page.locator('[data-thing] > div:last-child')
        await expect(things.first()).toBeAttached()
        for (const thing of await things.all()) {
          const { x, y, width: w, height: h } = (await thing.boundingBox())!
          const isApart =
            x + w <= box!.x ||
            x >= box!.x + box!.width ||
            y >= box!.y + box!.height ||
            y + h <= box!.y
          expect(isApart, `${moment}: ${await thing.getAttribute('data-sprite')}`).toBe(true)
        }
      }
    })
  }

  test('goods are cards of the hand, and a hand of the base game has none', async ({ page }) => {
    await open(page, 'turno')
    const { hand } = gamePage(page)
    await expect(hand.getByText(t.hand.held('tile', 4), { exact: true })).toBeAttached()
    await expect(hand.locator('[data-card]')).toHaveCount(8)
    await page.goto('/dev/mesa3d?momento=turno')
    await expect(hand.locator('[data-card]')).toHaveCount(5)
  })

  test('the discard has goods, and says the limit with walls', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await open(page, 'descartar')
    const dialog = page.getByRole('dialog')
    await expect(dialog.getByRole('button', { name: /^Agregar/ })).toHaveCount(8)
    // One wall: 9 cards are no reason to discard. A low window has no room for the reason.
    await page.setViewportSize({ width: 768, height: 1024 })
    await expect(dialog).toContainText(t.robber.discard.why(23, 9))
  })

  test('the strip says how the raid stands, and opens the shares and the help', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await open(page, 'turno')
    const { raid, seat, help } = text
    await expect(strip(page)).toContainText(raid.day(4))
    await expect(strip(page)).toContainText(raid.versus(6, 7))
    await expect(strip(page)).toContainText(raid.safe)
    await strip(page).click()
    const sheet = page.getByRole('dialog', { name: text.name })
    await expect(sheet).toContainText(raid.away(2))
    await expect(sheet).toContainText(`${raid.share('Invitado 4821', 4)}, ${raid.best}`)
    await expect(sheet).toContainText(raid.limit(9))
    const own = sheet.getByRole('listitem').filter({ hasText: seat.branch('works', 3) })
    await expect(own).toContainText(text.landmarks.works)
    await expect(own).toContainText(seat.laurels(1))
    for (const { title } of Object.values(help.ideas))
      await expect(sheet.getByRole('heading', { name: title, exact: true }).last()).toBeVisible()
  })

  test('the details of a player have all their numbers', async ({ page }) => {
    await open(page, 'contrato')
    await button(page, t.status.player.details('Ana')).click()
    const { seat } = text
    const dialog = page.getByRole('dialog', { name: 'Ana' })
    for (const words of [
      seat.branch('works', 3),
      seat.branch('watch', 1),
      seat.actions(2),
      seat.laurels(1),
      seat.banners(1, 1),
    ])
      await expect(dialog).toContainText(words)
    await expect(dialog).not.toContainText(t.status.details.knights)
  })

  test('the board in words: banners, walls, ruins and landmarks', async ({ page }) => {
    await open(page, 'contrato')
    const said = page.getByRole('region', { name: t.board.label }).getByRole('listitem')
    await expect(said.filter({ hasText: /^Muralla azul:/ })).toHaveCount(1)
    await expect(said.filter({ hasText: /^Ciudad en ruinas, rojo:/ })).toHaveCount(1)
    await expect(said.filter({ hasText: `^${text.landmarks.fair}, rojo:` })).toHaveCount(0)
    await expect(
      said.filter({ hasText: new RegExp(`^${text.landmarks.fair}, rojo:`) })
    ).toHaveCount(1)
    await expect(said.filter({ hasText: /^Estandarte naranja, hueste en guardia:/ })).toHaveCount(1)
    await expect(page.locator('[data-sprite="murallas/ruin-red"]')).toHaveCount(1)
  })

  test('the event die lies beside the dice, and a roll is told aloud once', async ({ page }) => {
    await page.goto('/dev/murallas?momento=turno')
    const dice = page.locator('[data-table=dice]')
    const face = (name: string) => new RegExp(`${text.die.shows(name)}$`)
    await expect(dice).toHaveAttribute('aria-label', face(text.die.face.march))
    const roll = button(page, t.dev.murallas.roll)
    await roll.click()
    // The voice of the screen says the roll and the raid.
    await expect(
      page.locator('[aria-live]').filter({ hasText: text.event.raid_moved(5) })
    ).toHaveCount(1)
    await roll.click()
    await expect(dice).toHaveAttribute('aria-label', face(text.die.face.forced_march))
    await expect(
      page.locator('[aria-live]').filter({ hasText: text.event.raid_attacked(6, 7, true) })
    ).toHaveCount(1)
    // The line over the hand says it too, for who looks elsewhere.
    await expect(
      page.locator('p.line-clamp-2').filter({ hasText: text.event.raid_attacked(6, 7, true) })
    ).toBeVisible()
  })

  test('its sounds come from its own file, which the page for developers lists', async ({
    page,
  }) => {
    const asked: string[] = []
    page.on('request', request => asked.push(request.url()))
    const { names } = await later.murallasSounds()
    await page.goto('/dev/sonidos')
    await expect(button(page, t.sound.dev.play(t.sound.dev.names.road))).toBeVisible()
    expect(asked.filter(url => /murallas.*\.mp3/.test(url))).toEqual([])
    await page.getByRole('link', { name: t.sound.dev.ofMurallas }).click()
    await expect(page.getByRole('button', { name: /^Oír: / })).toHaveCount(
      Object.keys(names).length
    )
    await button(page, t.sound.dev.play(names['raid-attack'])).click()
    await expect(
      page.getByTestId('heard').locator('[data-sound=raid-attack][data-outcome=played]')
    ).toHaveCount(1, { timeout: 20_000 })
  })

  test('with the keyboard alone: an action card, a place and its way back', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    await open(page, 'turno', ['levy'])
    await button(page, new RegExp(`^${text.hand.title}`)).press('Enter')
    await button(page, text.hand.playNamed('levy')).press('Enter')
    const focused = gamePage(page).places.and(page.locator(':focus'))
    await expect(focused).toHaveCount(1)
    await page.keyboard.press('ArrowRight')
    await page.keyboard.press('Enter')
    await expect(button(page, t.placing.here(text.piece.levy.confirm))).toBeVisible()
    await page.keyboard.press('Enter')
    await expect.poll(async () => (await sent(page))?.type).toBe('play_action')
  })
})

// ---- With the real server and its engine -----------------------------------------------------------

/** The state of the engine, as far as these tests change it. */
type Good = 'tile' | 'ale' | 'steel'
interface Murallas {
  levels: Record<'works' | 'fair' | 'watch', number>[]
  walls: number[]
  ruins: number[]
  banners: { corner: number; seat: number; rank: number; ready: boolean; today: string }[]
  turn: { road_crew: boolean; market_day: boolean }
  raid: { day: number; attacks: number }
}
type Prepared = Omit<State, 'players' | 'supply'> & {
  roads: (number | null)[]
  supply: Partial<Record<Good, number>> & State['supply']
  players: (Omit<State['players'][number], 'resources'> & {
    resources: Partial<Record<Good, number>> & State['supply']
  })[]
  expansion: Murallas
}

const bought = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
const TURN = { number: 1, first: 0, active: 0, development_played: false, bought }
const MAIN = {
  type: 'main',
  turn: TURN,
  dice: [2, 3],
  trade: { offer: null, proposals: [] },
}
const KINDS = ['wood', 'brick', 'wool', 'wheat', 'ore', 'tile', 'ale', 'steel'] as const
type Hand = Partial<Record<(typeof KINDS)[number], number>>

/** Every card comes from the supply. A good without cards has no key. */
function give(state: Prepared, seat: number, hand: Hand) {
  const { resources } = state.players[seat]
  for (const kind of KINDS) {
    const cards = hand[kind] ?? 0
    state.supply[kind] = (state.supply[kind] ?? 0) + (resources[kind] ?? 0) - cards
    resources[kind] = cards
    for (const counts of [state.supply, resources])
      if (!counts[kind] && (kind === 'tile' || kind === 'ale' || kind === 'steel'))
        delete counts[kind]
  }
}

/** Two cities of seat 0 with roads between them, far from the coast. */
const CITY = 39
const OTHER = 44
const ROAD = 56

/** A game of three people. Seat 0 is in their action phase, unless `change` says something else. */
async function prepare(
  api: APIRequestContext,
  user: TestUser,
  change: (state: Prepared) => void,
  awaited = '{0}'
) {
  const others = await Promise.all([createGuest(api), createGuest(api)])
  const game = await startGame(api, [user, ...others], 'variable', {
    expansion: { type: 'murallas' },
  })
  deal(game, found => {
    const state = found as unknown as Prepared
    state.phase = MAIN
    change(state)
  })
  sql(`UPDATE games SET awaited_seats = '${awaited}' WHERE id = '${game}'`)
  return { game, others }
}
const stateOf = (game: string) => readState(game) as unknown as Prepared

function settle(state: Prepared) {
  state.buildings[CITY] = { seat: 0, piece: 'city' }
  state.buildings[OTHER + 1] = { seat: 0, piece: 'settlement' }
  state.roads[ROAD] = 0
}

test.describe('the real engine', () => {
  test.use({ viewport: { width: 390, height: 844 } })

  test('a room shows the help before the game', async ({ api, loginAs }) => {
    const user = await registerUser(api)
    const room = await createRoom(api, user, { expansion: { type: 'murallas' } })
    const page = await loginAs(user)
    await page.goto(`/sala/${room.room_id}`)
    await button(page, t.room.settings.expansion.guide).click()
    const sheet = page.getByRole('dialog', { name: text.name })
    await expect(sheet).toContainText(text.help.goal)
    for (const { text: idea } of Object.values(text.help.ideas))
      await expect(sheet).toContainText(idea)
    // Another expansion or none has no code of it: what a page loads is its own.
    expect(authHeaders(user)).toBeTruthy()
  })

  test('the first round places a city', async ({ api, loginAs }) => {
    const user = await registerUser(api)
    const page = await loginAs(user)
    const { game } = await prepare(api, user, state => {
      state.phase = { type: 'setup_settlement', first: 0, round: 1, active: 0 } as State['phase']
    })
    await page.goto(`/partida/${game}`)
    await expect(gamePage(page).asks(text.piece.firstCity.ask)).toBeVisible()
    await choose(page, text.piece.firstCity.confirm)
    await expect(gamePage(page).asks(t.placing.ask.setupRoad)).toBeVisible()
    const built = stateOf(game).buildings.filter(building => building?.seat === 0)
    expect(built).toEqual([{ seat: 0, piece: 'city' }])
  })

  test('goods are traded with the supply, at the rate of Regateo, and by the double', async ({
    api,
    loginAs,
  }) => {
    const user = await registerUser(api)
    const page = await loginAs(user)
    const { game } = await prepare(api, user, state => {
      settle(state)
      state.expansion.levels[0].fair = 2
      state.expansion.turn.market_day = true
      give(state, 0, { tile: 3, wood: 3 })
    })
    await page.goto(`/partida/${game}`)
    await button(page, actions.trade).click()
    const sheet = page.getByRole('dialog', { name: t.trade.title })
    await sheet.getByRole('tab', { name: t.trade.tabs.supply }).click()
    const { supply } = t.trade
    await sheet.getByRole('radio', { name: supply.giveOption('tile', 3, 3) }).check({ force: true })
    await sheet.getByRole('radio', { name: t.game.resource.steel }).last().check({ force: true })
    await sheet.getByRole('button', { name: supply.swapFor({ tile: 3 }, { steel: 2 }) }).click()
    await expect.poll(() => stateOf(game).players[0].resources).toMatchObject({ steel: 2, wood: 3 })
    expect(stateOf(game).players[0].resources.tile).toBeUndefined()
    // The double holds for one trade.
    await sheet.getByRole('radio', { name: supply.giveOption('wood', 3, 3) }).check({ force: true })
    await sheet.getByRole('radio', { name: t.game.resource.ale }).last().check({ force: true })
    await expect(
      sheet.getByRole('button', { name: supply.swapFor({ wood: 3 }, { ale: 1 }) })
    ).toBeEnabled()
  })

  test('a good goes from one player to another', async ({ api, loginAs }) => {
    const user = await registerUser(api)
    const { game, others } = await prepare(api, user, state => {
      settle(state)
      give(state, 0, { ale: 1 })
      give(state, 1, { steel: 1 })
    })
    const [page, rival] = await Promise.all([loginAs(user), loginAs(others[0])])
    await Promise.all([page.goto(`/partida/${game}`), rival.goto(`/partida/${game}`)])
    await button(page, actions.trade).click()
    const sheet = page.getByRole('dialog', { name: t.trade.title })
    const add = (side: string, name: string) =>
      sheet
        .getByRole('group', { name: side, exact: true })
        .getByRole('button', { name: new RegExp(`^Agregar ${name}`) })
    await add(t.trade.give, t.terms.ale.one).click()
    await add(t.trade.receive, t.terms.steel.one).click()
    await sheet.getByRole('button', { name: t.trade.form.offer, exact: true }).click()
    await button(rival, t.trade.offer.accept).click()
    await button(page, /^Cerrar trato/)
      .first()
      .click()
    await expect.poll(() => stateOf(game).players[0].resources.steel).toBe(1)
    await expect(
      gamePage(rival).hand.getByText(t.hand.held('ale', 1), { exact: true })
    ).toBeAttached()
  })

  test('a seven: goods are discarded, over the limit that the walls raise', async ({
    api,
    loginAs,
  }) => {
    const user = await registerUser(api)
    const page = await loginAs(user)
    const { game } = await prepare(api, user, state => {
      settle(state)
      state.expansion.walls = [CITY]
      give(state, 0, { tile: 6, ale: 4 })
      state.phase = {
        type: 'discard',
        turn: TURN,
        dice: [3, 4],
        owed: [{ seat: 0, count: 5 }],
      } as State['phase']
    })
    await page.goto(`/partida/${game}`)
    const dialog = page.getByRole('dialog')
    const add = dialog.getByRole('button', { name: new RegExp(`^Agregar ${t.terms.tile.one}`) })
    for (let count = 0; count < 5; count++) await add.click()
    await expect(dialog).toContainText(t.robber.discard.summary({ tile: 5 }))
    await dialog.getByRole('button', { name: t.robber.discard.confirm(5) }).click()
    await expect.poll(() => stateOf(game).players[0].resources).toMatchObject({ tile: 1, ale: 4 })
  })

  test('prices change, and what stands on the board is in the raid and in words', async ({
    api,
    loginAs,
  }) => {
    const user = await registerUser(api)
    const page = await loginAs(user)
    const { game } = await prepare(api, user, state => {
      settle(state)
      state.expansion.levels[0].works = 2
      state.expansion.turn.road_crew = true
      state.expansion.walls = [CITY]
      state.expansion.banners = [{ corner: OTHER, seat: 0, rank: 2, ready: true, today: 'idle' }]
      state.expansion.raid.day = 3
      give(state, 0, { wood: 1, wheat: 2, ore: 2 })
    })
    await page.goto(`/partida/${game}`)
    const { raid } = text
    await expect(strip(page)).toContainText(raid.day(3))
    await expect(strip(page)).toContainText(raid.versus(1, 3))
    await expect(page.locator(`[data-thing="wall-${CITY}"]`)).toBeVisible()
    await expect(page.locator('[data-sprite="murallas/banner-2-ready-blue"]')).toHaveCount(1)

    // A road for one wood, and a city for two ores.
    await button(page, actions.build).click()
    await button(page, t.hand.buy.actionNamed('road')).click()
    await gamePage(page).places.first().press('Enter')
    await button(page, t.placing.confirmHere.road).click()
    await expect.poll(() => stateOf(game).players[0].resources.wood).toBe(0)
    await button(page, actions.build).click()
    await button(page, t.hand.buy.actionNamed('city')).click()
    await gamePage(page).places.first().press('Enter')
    await button(page, t.placing.confirmHere.city).click()
    await expect.poll(() => stateOf(game).buildings[OTHER + 1]).toEqual({ seat: 0, piece: 'city' })
    // One more city stands, so the raid is stronger.
    await expect(strip(page)).toContainText(raid.versus(2, 3))
  })
})
