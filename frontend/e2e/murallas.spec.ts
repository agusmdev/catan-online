/**
 * Murallas y Estandartes on the flat board and in the panels. First what the screen shows and sends over
 * the examples of the contract, at /dev/murallas. Then real games: the server and its engine judge every
 * move. Dice and decks decide when one is possible, so those games are prepared in the database: `deal`.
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
  playStep,
  registerUser,
  startGame,
  storeFinishedGame,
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

/** Nobody answers on the page of the examples, so the place is asked for again. This leaves it. */
async function leave(page: Page) {
  const { places } = gamePage(page)
  await expect(async () => {
    if (await places.count()) await page.keyboard.press('Escape')
    await expect(places).toHaveCount(0, { timeout: 500 })
  }).toPass()
}

/** From the panel for building to the question about the place. */
async function take(page: Page, piece: { name: string; confirm: string }) {
  await button(page, actions.build).click()
  await button(page, t.hand.buy.offerNamed(piece.confirm, piece.name)).click()
}

test.describe('every way through a screen ends in the move of the contract', () => {
  test.use({ viewport: { width: 390, height: 844 } })

  test('pieces: recruit, rally, promote and chase', async ({ page }) => {
    await open(page, 'turno')
    const { recruit, rally, promote, chase } = text.piece
    const send = async (piece: typeof recruit, place?: string) => {
      await take(page, piece)
      await choose(page, piece.confirm, place)
      const move = await sent(page)
      await leave(page)
      return move
    }
    expect(await send(recruit)).toEqual({ type: 'recruit', corner: expect.any(Number) })
    expect(await send(rally)).toEqual({ type: 'rally', corner: 35 })
    expect(await send(promote, 'corner-39')).toEqual({ type: 'promote', corner: 39 })
    expect(await send(chase)).toEqual({ type: 'chase_robber', corner: 39 })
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
    await expect.poll(() => sent(page)).toEqual({ type: 'improve', branch: 'fair', site: null })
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
      await leave(page)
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
    const roll = button(page, t.dev.walls.roll)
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
    // The bar takes no press just after it changes, so a person presses again.
    await expect(async () => {
      await button(page, new RegExp(`^${text.hand.title}`)).press('Enter')
      await expect(button(page, text.hand.playNamed('levy'))).toBeVisible({ timeout: 1000 })
    }).toPass()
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

// ---- The numbers of the rules -----------------------------------------------------------------------

test('every number on the screen is the one of the engine', () => {
  const engine = (file: string) =>
    readFileSync(
      fileURLToPath(new URL(`../../engine/expansions/murallas/${file}.blood`, import.meta.url)),
      'utf8'
    )
  const source = ['murallas', 'branches', 'banners', 'raid', 'actions', 'city'].map(engine).join()
  const constant = (name: string) => {
    const found = source.match(
      new RegExp(`const MURALLAS_${name}: [^=]+= (?:.*?by: )?(\\[.*?\\]|\\d+)`)
    )
    if (!found) throw new Error(`the engine has no MURALLAS_${name}`)
    return JSON.parse(found[1]) as number | number[]
  }
  const rules = readFileSync(
    fileURLToPath(new URL('../src/features/expansions/murallas/rules.ts', import.meta.url)),
    'utf8'
  )
  const ours = (name: string) => {
    const found = rules.match(new RegExp(`\\b${name}: (\\[.*?\\]|\\d+|\\{.*?\\})`))
    if (!found) throw new Error(`rules.ts has no ${name}`)
    return JSON.parse(found[1].replace(/(\w+):/g, '"$1":'))
  }
  const same: Record<string, string> = {
    pointsToWin: 'POINTS_TO_WIN',
    levelCost: 'LEVEL_COST',
    abilityLevel: 'ABILITY_LEVEL',
    landmarkLevel: 'LANDMARK_LEVEL',
    banners: 'BANNERS',
    topRank: 'TOP_RANK',
    attackDay: 'ATTACK_DAY',
    mostAttacks: 'MOST_ATTACKS',
    mostLaurels: 'MOST_LAURELS',
    actionsHeld: 'HAND',
    actionsPlayed: 'PLAYS',
    scoutDays: 'SCOUTS',
    wallCards: 'WALL_CARDS',
  }
  for (const [mine, theirs] of Object.entries(same))
    expect(ours(mine), mine).toEqual(constant(theirs))
  for (const item of ['wall', 'repair', 'recruit', 'promote']) {
    const cost = constant(`COST_${item.toUpperCase()}`) as number[]
    const cards = Object.fromEntries(
      KINDS.map((kind, index) => [kind, cost[index]]).filter(([, count]) => count)
    )
    expect(ours(item), item).toEqual(cards)
  }
})

// ---- Real games ------------------------------------------------------------------------------------

type Good = 'tile' | 'ale' | 'steel'
type Branch = 'works' | 'fair' | 'watch'
type ActionCard = keyof typeof text.actions
interface Banner {
  corner: number
  seat: number
  rank: number
  ready: boolean
  today: 'idle' | 'rallied' | 'acted'
}
/** The state of the engine, as far as these tests change it. */
interface Murallas {
  levels: Record<Branch, number>[]
  landmarks: Record<Branch, { seat: number; corner: number } | null>
  walls: number[]
  ruins: number[]
  banners: Banner[]
  raid: { day: number; attacks: number }
  deck: Record<ActionCard, number>
  hands: Record<ActionCard, number>[]
  turn: { road_crew: boolean; market_day: boolean; actions_played: number }
}
type Prepared = Omit<State, 'players' | 'supply' | 'phase'> & {
  phase: object & { type: string }
  roads: (number | null)[]
  supply: Partial<Record<Good, number>> & State['supply']
  players: (Omit<State['players'][number], 'resources'> & {
    resources: Partial<Record<Good, number>> & State['supply']
  })[]
  expansion: Murallas
}

const bought = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
const turnOf = (active: number) => ({
  number: 1 + active,
  first: 0,
  active,
  development_played: false,
  bought,
})
const MAIN = {
  type: 'main',
  turn: turnOf(0),
  dice: [2, 3],
  trade: { offer: null, proposals: [] },
}
/** Something that a player owes in the turn of another. */
const owed = (phase: object) => ({
  type: 'expansion',
  turn: turnOf(1),
  phase: { type: 'murallas', phase },
})
const KINDS = ['wood', 'brick', 'wool', 'wheat', 'ore', 'tile', 'ale', 'steel'] as const
type Hand = Partial<Record<(typeof KINDS)[number], number>>

/** Every card comes from the supply. A good without cards has no key. */
function give(state: Prepared, seat: number, hand: Hand) {
  const { resources } = state.players[seat]
  for (const kind of KINDS) {
    const cards = hand[kind] ?? 0
    state.supply[kind] = (state.supply[kind] ?? 0) + (resources[kind] ?? 0) - cards
    resources[kind] = cards
    if (kind !== 'tile' && kind !== 'ale' && kind !== 'steel') continue
    for (const counts of [state.supply, resources]) if (!counts[kind]) delete counts[kind]
  }
}
/** An action card comes from its deck. */
function hold(state: Prepared, ...cards: ActionCard[]) {
  for (const card of cards) {
    state.expansion.deck[card]--
    state.expansion.hands[0][card]++
  }
}

/**
 * Where seat 0 lives: a city and a settlement at the south coast, and a road from both to the middle
 * of the island: LAND, BEND and FAR, which are free.
 */
const CITY = 44
const SETTLEMENT = 45
const [LAND, BEND, FAR] = [39, 40, 34]
const ROADS = [56, 57, 58, 50]
/** Seat 1 at the north. */
const RIVAL = { city: 8, road: 7, corner: 4 }

const bannerAt = (corner: number, more: Partial<Banner> = {}): Banner => ({
  corner,
  seat: 0,
  rank: 2,
  ready: true,
  today: 'idle',
  ...more,
})

/** A game of three people in the action phase of seat 0, unless `change` says something else. */
async function prepare(
  api: APIRequestContext,
  user: TestUser,
  change: (state: Prepared) => void = () => undefined
) {
  const others = await Promise.all([createGuest(api), createGuest(api)])
  const game = await startGame(api, [user, ...others], 'variable', {
    expansion: { type: 'murallas' },
  })
  deal(game, found => {
    const state = found as unknown as Prepared
    state.phase = MAIN
    state.buildings[CITY] = { seat: 0, piece: 'city' }
    state.buildings[SETTLEMENT] = { seat: 0, piece: 'settlement' }
    for (const road of ROADS) state.roads[road] = 0
    state.buildings[RIVAL.city] = { seat: 1, piece: 'city' }
    state.roads[RIVAL.road] = 1
    change(state)
  })
  sql(`UPDATE games SET awaited_seats = '{0}' WHERE id = '${game}'`)
  return { game, others }
}
const stateOf = (game: string) => readState(game) as unknown as Prepared
const partOf = (game: string) => stateOf(game).expansion

async function play(
  api: APIRequestContext,
  loginAs: (user: TestUser) => Promise<Page>,
  change?: (state: Prepared) => void
) {
  const user = await registerUser(api)
  const { game, others } = await prepare(api, user, change)
  const page = await loginAs(user)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto(`/partida/${game}`)
  await expect(strip(page)).toBeAttached({ timeout: 20_000 })
  return { page, game, others }
}
const thing = (page: Page, key: string) => page.locator(`[data-thing="${key}"]`)

test.describe('real games, on a phone', () => {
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
  })

  test('the first round places a city, and its road', async ({ api, loginAs }) => {
    const { page, game } = await play(api, loginAs, state => {
      state.phase = { type: 'setup_settlement', first: 0, round: 1, active: 0 }
      state.buildings.fill(null)
      state.roads.fill(null)
    })
    await expect(gamePage(page).asks(text.piece.firstCity.ask)).toBeVisible()
    await choose(page, text.piece.firstCity.confirm)
    await expect(page.getByText(text.setup.road.own)).toBeVisible()
    await gamePage(page).places.first().press('Enter')
    await button(page, t.placing.confirmHere.road).click()
    await expect.poll(() => stateOf(game).roads.filter(seat => seat === 0)).toHaveLength(1)
    expect(stateOf(game).buildings.filter(Boolean)).toEqual([{ seat: 0, piece: 'city' }])
  })

  test('a wall goes round a city, and raises the defence', async ({ api, loginAs }) => {
    const { page, game } = await play(api, loginAs, state => {
      give(state, 0, { wood: 1, brick: 1, ore: 1 })
    })
    await expect(strip(page)).toContainText(text.raid.versus(2, 0))
    await take(page, text.piece.wall)
    await choose(page, text.piece.wall.confirm)
    await expect(thing(page, `wall-${CITY}`)).toBeAttached()
    await expect(strip(page)).toContainText(text.raid.versus(2, 1))
    expect(partOf(game).walls).toEqual([CITY])
    // The piece is done: nothing is left on trial, and nobody asks for another one.
    await expect(gamePage(page).places).toHaveCount(0)
  })

  test('a banner marches in two steps and displaces a weaker one', async ({ api, loginAs }) => {
    const { page, game } = await play(api, loginAs, state => {
      state.expansion.banners = [bannerAt(FAR, { seat: 1, rank: 1, ready: false }), bannerAt(LAND)]
    })
    const { march } = text.piece
    await take(page, march)
    await page.locator(`[data-target="corner-${LAND}"]`).press('Enter')
    await expect(gamePage(page).asks(march.askTo)).toBeVisible()
    await choose(page, march.confirm, `corner-${FAR}`)
    // The other one has no road to go along, and goes back to its owner.
    await expect
      .poll(() => partOf(game).banners)
      .toEqual([bannerAt(FAR, { ready: false, today: 'acted' })])
    await expect(thing(page, `banner-${FAR}`)).toBeAttached()
    await expect(thing(page, `banner-${LAND}`)).toHaveCount(0)
    await expect(gamePage(page).places).toHaveCount(0)
  })

  test('a level that takes a landmark asks for its city', async ({ api, loginAs }) => {
    const { page, game } = await play(api, loginAs, state => {
      state.expansion.levels[0].works = 2
      give(state, 0, { tile: 5 })
    })
    await openBranches(page)
    await button(page, text.branch.raiseNamed('works', 3)).click()
    await choose(page, text.piece.site('works').confirm)
    await expect(thing(page, 'landmark-works')).toBeAttached()
    expect(partOf(game).landmarks.works).toEqual({ seat: 0, corner: CITY })
    expect(partOf(game).levels[0].works).toBe(3)
    await openBranches(page)
    await expect(
      page.getByText(text.branch.landmark('works', { name: '', me: true }, false))
    ).toBeVisible()
  })

  test('the raid sacks in the turn of another: the player chooses the city', async ({
    api,
    loginAs,
  }) => {
    const { page, game } = await play(api, loginAs, state => {
      state.buildings[SETTLEMENT] = { seat: 0, piece: 'city' }
      state.phase = owed({ type: 'sack', dice: [2, 3], pending: [0] })
    })
    await expect(gamePage(page).asks(text.piece.yield.ask)).toBeVisible()
    await choose(page, text.piece.yield.confirm, `corner-${CITY}`)
    await expect(page.locator('[data-sprite^="murallas/ruin-"]').first()).toBeAttached()
    expect(partOf(game).ruins).toEqual([CITY])
    // The turn of the other goes on with its dice.
    expect(stateOf(game).phase.type).toBe('main')
    await expect(gamePage(page).places).toHaveCount(0)
  })

  test('a displaced banner withdraws in the turn of another', async ({ api, loginAs }) => {
    const { page, game } = await play(api, loginAs, state => {
      state.expansion.banners = [bannerAt(LAND, { seat: 1, ready: false, today: 'acted' })]
      state.phase = owed({ type: 'retreat', dice: [2, 3], seat: 0, rank: 2, origin: LAND })
    })
    await expect(gamePage(page).asks(text.piece.withdraw.ask)).toBeVisible()
    await choose(page, text.piece.withdraw.confirm, `corner-${BEND}`)
    await expect(thing(page, `banner-${BEND}`)).toBeAttached()
    expect(partOf(game).banners).toContainEqual(
      expect.objectContaining({ corner: BEND, seat: 0, rank: 2, ready: false })
    )
  })

  test('action cards: one with a place, one with a dialog, one that is sold', async ({
    api,
    loginAs,
  }) => {
    const { page, game } = await play(api, loginAs, state => {
      hold(state, 'masons', 'scouts', 'toll')
      state.expansion.raid.day = 4
    })
    const { hand } = text
    await openCards(page)
    // Nobody has more cards than this player, and the panel says so.
    await expect(button(page, hand.playNamed('toll'))).toBeDisabled()
    await expect(page.getByText(hand.blocked.toll)).toBeVisible()
    await button(page, hand.playNamed('masons')).click()
    await choose(page, text.piece.masons.confirm)
    await expect(thing(page, `wall-${CITY}`)).toBeAttached()

    await openCards(page)
    await button(page, hand.playNamed('scouts')).click()
    const dialog = page.getByRole('dialog', { name: /^¿/ })
    await dialog
      .getByRole('radio', { name: new RegExp(`^${hand.dialog.back}`) })
      .check({ force: true })
    await dialog.getByRole('button', { name: hand.playNamed('scouts') }).click()
    await expect(strip(page)).toContainText(text.raid.day(2))

    await openCards(page)
    await expect(page.getByText(hand.played(2))).toBeVisible()
    await button(page, hand.sellNamed('toll')).click()
    await dialog.getByRole('button', { name: hand.sellNamed('toll') }).click()
    await expect(
      gamePage(page).hand.getByText(t.hand.held('ale', 1), { exact: true })
    ).toBeAttached()
    const { hands, turn } = partOf(game)
    expect(turn.actions_played).toBe(2)
    expect(Object.values(hands[0]).every(count => count === 0)).toBe(true)
  })

  test('goods are traded with the supply, at the rate of Regateo, and by the double', async ({
    api,
    loginAs,
  }) => {
    const { page, game } = await play(api, loginAs, state => {
      state.expansion.levels[0].fair = 2
      state.expansion.turn.market_day = true
      // Two cards of each, and three of the one that is given: no port decides anything here.
      give(state, 0, { tile: 4 })
    })
    await button(page, actions.trade).click()
    const sheet = page.getByRole('dialog', { name: t.trade.title })
    await sheet.getByRole('tab', { name: t.trade.tabs.supply }).click()
    const { supply } = t.trade
    await sheet
      .getByRole('group', { name: supply.give })
      .getByRole('radio', { name: new RegExp(`^${t.game.resource.tile}`) })
      .check({ force: true })
    await expect(sheet).toContainText(text.branch.rate)
    await sheet
      .getByRole('group', { name: supply.receive })
      .getByRole('radio', { name: t.game.resource.steel })
      .check({ force: true })
    await sheet.getByRole('button', { name: /^Cambiar .* por 2 de acero$/ }).click()
    await expect.poll(() => stateOf(game).players[0].resources.steel).toBe(2)
    expect(partOf(game).turn.market_day).toBe(false)
    await page.keyboard.press('Escape')
    await expect(
      gamePage(page).hand.getByText(t.hand.held('steel', 2), { exact: true })
    ).toBeAttached()
  })

  test('a good goes from one player to another', async ({ api, loginAs }) => {
    const { page, game, others } = await play(api, loginAs, state => {
      give(state, 0, { ale: 1 })
      give(state, 1, { steel: 1 })
    })
    const rival = await loginAs(others[0])
    await rival.goto(`/partida/${game}`)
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
    const { page, game } = await play(api, loginAs, state => {
      state.expansion.walls = [CITY]
      give(state, 0, { tile: 6, ale: 4 })
      state.phase = { type: 'discard', turn: turnOf(1), dice: [3, 4], pending: [0] }
    })
    const dialog = page.getByRole('dialog')
    const add = dialog.getByRole('button', { name: new RegExp(`^Agregar ${t.terms.tile.one}`) })
    for (let count = 0; count < 5; count++) await add.click()
    await expect(dialog).toContainText(t.robber.discard.summary({ tile: 5 }))
    await dialog.getByRole('button', { name: t.robber.discard.confirm(5) }).click()
    await expect.poll(() => stateOf(game).players[0].resources).toMatchObject({ tile: 1, ale: 4 })
  })

  test('prices follow the action cards and the branches', async ({ api, loginAs }) => {
    const { page, game } = await play(api, loginAs, state => {
      state.expansion.levels[0].works = 2
      state.expansion.turn.road_crew = true
      give(state, 0, { wood: 1, wheat: 2, ore: 2 })
    })
    // A road for one wood, and a city for two ores.
    const build = async (item: 'road' | 'city') => {
      await button(page, actions.build).click()
      await button(page, t.hand.buy.actionNamed(item)).click()
      await gamePage(page).places.first().press('Enter')
      await button(page, t.placing.confirmHere[item]).click()
    }
    await build('road')
    await expect.poll(() => stateOf(game).players[0].resources.wood).toBe(0)
    await build('city')
    await expect.poll(() => stateOf(game).buildings[SETTLEMENT]).toEqual({ seat: 0, piece: 'city' })
  })

  test('a roll has its third die, and the raid follows it', async ({ api, loginAs }) => {
    const { page, game } = await play(api, loginAs, state => {
      state.phase = { type: 'roll', turn: turnOf(0) }
      state.expansion.raid.day = 1
    })
    await gamePage(page).roll.click()
    await expect(page.locator('[data-table=dice]')).toHaveAttribute(
      'aria-label',
      new RegExp(text.die.shows('.+'))
    )
    await expect(strip(page)).toContainText(text.raid.day(partOf(game).raid.day))
  })

  test('against bots, turn after turn', async ({ api, loginAs }) => {
    test.setTimeout(150_000)
    const user = await registerUser(api)
    const headers = authHeaders(user)
    const { room_id } = await createRoom(api, user, {
      expansion: { type: 'murallas' },
      players: 4,
      turn_seconds: null,
      bots: 'medium',
    })
    for (const seat of [1, 2, 3])
      await api.put(`/rooms/${room_id}/seats/${seat}/bot`, { headers, data: {} })
    const started = await api.post(`/rooms/${room_id}/start`, { headers })
    const { game_id } = (await started.json()) as { game_id: string }
    const page = await loginAs(user)
    await page.emulateMedia({ reducedMotion: 'reduce' })
    await page.goto(`/partida/${game_id}`)
    const { firstCity, yield: pays, withdraw } = text.piece
    const { turn } = gamePage(page)
    const hasPlayed = async () =>
      (await turn.count()) > 0 && Number((await turn.first().innerText()).match(/\d+/)?.[0]) > 12
    await expect(async () => {
      for (const { ask, confirm } of [firstCity, pays, withdraw])
        if (await gamePage(page).asks(ask).isVisible()) await choose(page, confirm)
      await playStep(page, hasPlayed)
      expect(
        (stateOf(game_id).phase as { turn?: { number: number } }).turn?.number
      ).toBeGreaterThan(12)
    }).toPass({ intervals: [100], timeout: 140_000 })
    await expect(strip(page)).toBeAttached()
  })

  test('a finished game: who won, the goods of everybody, and the replay', async ({
    api,
    loginAs,
  }) => {
    test.setTimeout(90_000)
    const user = await registerUser(api)
    const game = await storeFinishedGame(api, [user, null, null], {
      expansion: { type: 'murallas' },
    })
    const page = await loginAs(user)
    await page.goto(`/partida/${game}/resumen`)
    const goods = page.getByRole('row', { name: new RegExp(`^${t.game.resource.tile}`) })
    await expect(goods).toBeVisible({ timeout: 20_000 })
    await page.goto(`/partida/${game}/repeticion`)
    await expect(
      page.locator('[data-thing^="banner-"], [data-thing^="wall-"]').first()
    ).toBeAttached({
      timeout: 30_000,
    })
  })
})
