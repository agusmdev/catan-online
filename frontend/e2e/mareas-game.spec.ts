/**
 * A game of Mareas in real browsers: two people, one at a desk and one with a phone, and two bots. The bot
 * of the engine says what each person does, and the person does it by hand on the page, with every
 * button and place that the move needs. CI plays the beginning. A whole game takes about 20 minutes:
 *
 *   MAREAS_GAME=faros MAREAS_GAME_FOLDER=/tmp/game bun run test:e2e e2e/mareas-game.spec.ts
 *
 * With MAREAS_GAME_VIEW=low both see the 3D table, which is slower without a graphics card.
 */
import { spawn } from 'node:child_process'
import { createInterface } from 'node:readline'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import type { BoardView } from '../src/features/board3d/level'
import type { Move } from '../src/types/play'
import {
  authHeaders,
  createGuest,
  createRoom,
  expect,
  gamePage,
  joinRoom,
  registerUser,
  test,
  type Locator,
  type Page,
} from './fixtures'
import { DB_URL } from './support/stack'

const text = t.mareas
const SCENARIO = (process.env.MAREAS_GAME ?? 'dos_orillas') as keyof typeof text.scenarios
const FOLDER = process.env.MAREAS_GAME_FOLDER
/** Moves of the people in CI: the placement rounds and some turns. */
const MOVES = process.env.MAREAS_GAME ? Infinity : 24

test.use({ boardView: (process.env.MAREAS_GAME_VIEW ?? 'flat') as BoardView })

const RESOURCES = ['wood', 'brick', 'wool', 'wheat', 'ore'] as const
/** The other expansions add goods to a hand, which this game never has. */
const indexOf = (card: string) => RESOURCES.findIndex(resource => resource === card)
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })

interface Advice {
  seq: number
  phase: string
  seat: number | null
  move: Move | null
}

/** Asks support/adviser.py, which runs as long as the game. */
function adviser(game: string) {
  const script = fileURLToPath(new URL('support/adviser.py', import.meta.url))
  const child = spawn('uv', ['run', '--frozen', 'python', script, DB_URL, game], {
    cwd: fileURLToPath(new URL('../../backend', import.meta.url)),
    stdio: ['pipe', 'pipe', 'inherit'],
  })
  const lines = createInterface({ input: child.stdout })[Symbol.asyncIterator]()
  return {
    async ask(seats: number[]): Promise<Advice> {
      child.stdin.write(`${JSON.stringify(seats)}\n`)
      const { value, done } = await lines.next()
      if (done) throw new Error('the adviser has stopped')
      return JSON.parse(value as string) as Advice
    },
    close: () => child.kill(),
  }
}

/** Opens the panel for building, which lies on a wide table by itself while something can be bought. */
async function openShop(page: Page) {
  const road = button(page, t.hand.buy.actionNamed('road'))
  // Not the "Construir" of a row in the panel. It waits while a piece is on its way.
  const bar = page.getByRole('group', { name: t.game.screen.actions.label })
  const opens = bar.getByRole('button', { name: t.game.screen.actions.build, exact: true })
  await expect(opens).toBeEnabled()
  if (!(await road.isVisible())) await opens.click()
  await expect(road).toBeVisible()
}

const at = (page: Page, key: string) => page.locator(`[data-target="${key}"]`)

/** Tries a place and confirms it. */
async function put(page: Page, key: string, confirm: string) {
  await at(page, key).press('Enter')
  await expect(at(page, key)).toHaveAttribute('aria-pressed', 'true')
  await button(page, confirm).click()
}

/**
 * From what the phase asks for to what Mareas has in its place, or back. The button is there only while
 * the other one is asked for. A place alone does not tell: on a coast both may go there.
 */
async function swapTo(page: Page, label: string) {
  await expect(gamePage(page).places.first()).toBeVisible()
  const swap = button(page, label)
  if (await swap.isVisible()) {
    await swap.click()
    await expect(swap).toHaveCount(0)
  }
}

const add = (scope: Page | Locator, resource: (typeof RESOURCES)[number]) =>
  scope.locator('[data-add]').nth(RESOURCES.indexOf(resource))

async function playCard(
  page: Page,
  card: 'knight' | 'road_building' | 'year_of_plenty' | 'monopoly',
  choose?: (question: Locator) => Promise<void>
) {
  const play = t.hand.development.playNamed(card)
  const cards = page.getByRole('button', { name: /^Cartas \(\d+\)$/ })
  if (!(await button(page, play).isVisible())) await cards.click()
  await button(page, play).click()
  const question = page.getByRole('dialog', { name: t.hand.play.title(card) })
  await choose?.(question)
  await question.getByRole('button', { name: play, exact: true }).click()
}

/** The own moves of Mareas, by hand. */
async function sail(page: Page, move: Extract<Move, { type: 'expansion' }>['move']) {
  if (move.type !== 'mareas') throw new Error('not of this game')
  const { move: own } = move
  const { pieces } = text
  const start = async (piece: 'ship' | 'ship-from' | 'ram') => {
    await openShop(page)
    const { confirm, name } = pieces[piece]
    await button(page, t.hand.buy.offerNamed(confirm, name)).click()
  }
  switch (own.type) {
    case 'build_ship':
      await start('ship')
      return put(page, `edge-${own.edge}`, t.placing.here(pieces.ship.confirm))
    case 'move_ship':
      await start('ship-from')
      await at(page, `edge-${own.origin}`).press('Enter')
      await expect(gamePage(page).asks(pieces['ship-to'].ask)).toBeVisible()
      return put(page, `edge-${own.edge}`, t.placing.here(pieces['ship-to'].confirm))
    case 'place_ship':
      await swapTo(page, pieces['free-ship'].swap)
      return put(page, `edge-${own.edge}`, t.placing.here(pieces['free-ship'].confirm))
    case 'move_corsair':
      await swapTo(page, pieces.corsair.swap)
      return put(page, `hex-${own.hex}`, t.placing.here(pieces.corsair.confirm))
    case 'capture_ship':
      return put(page, `edge-${own.edge}`, t.placing.here(pieces.capture.confirm))
    case 'ram':
      await start('ram')
      return put(page, `edge-${own.edge}`, t.placing.here(pieces.ram.confirm))
  }
}

/** One move by hand. */
async function perform(page: Page, move: Move): Promise<void> {
  const game = gamePage(page)
  const { confirmHere, swap } = t.placing
  switch (move.type) {
    case 'roll_first':
    case 'roll_dice':
      return game.roll.click()
    case 'end_turn':
      return game.end.click()
    case 'place_settlement':
      return put(page, `corner-${move.corner}`, confirmHere.settlement)
    case 'place_road':
      await swapTo(page, swap.road)
      return put(page, `edge-${move.edge}`, confirmHere.road)
    case 'move_robber':
      await swapTo(page, swap.robber)
      return put(page, `hex-${move.hex}`, confirmHere.robber)
    case 'build_road':
    case 'build_settlement':
    case 'build_city': {
      const piece = move.type.slice('build_'.length) as 'road' | 'settlement' | 'city'
      await openShop(page)
      await button(page, t.hand.buy.actionNamed(piece)).click()
      const key = move.type === 'build_road' ? `edge-${move.edge}` : `corner-${move.corner}`
      return put(page, key, confirmHere[piece])
    }
    case 'buy_development': {
      await openShop(page)
      await button(page, t.hand.buy.actionNamed('development')).click()
      const buy = { name: t.hand.buy.action.development, exact: true }
      return page.getByRole('alertdialog').getByRole('button', buy).click()
    }
    case 'play_knight':
      return playCard(page, 'knight')
    case 'play_road_building':
      return playCard(page, 'road_building')
    case 'play_year_of_plenty':
      return playCard(page, 'year_of_plenty', async question => {
        for (const resource of RESOURCES)
          for (let i = 0; i < move.cards[resource]; i++) await add(question, resource).click()
      })
    case 'play_monopoly':
      return playCard(page, 'monopoly', question => {
        const radio = page.getByRole('radio', { name: t.game.resource[move.resource], exact: true })
        return question.locator('label').filter({ has: radio }).click()
      })
    case 'discard':
      {
        // It opens by itself, and this person has perhaps closed it after their own 7.
        const again = button(page, t.game.screen.actions.discard)
        await expect(add(page, 'wood').or(again).first()).toBeVisible()
        if (!(await add(page, 'wood').isVisible())) await again.click()
        await expect(add(page, 'wood')).toBeVisible()
      }
      for (const resource of RESOURCES)
        for (let i = 0; i < move.cards[resource]; i++) await add(page, resource).click()
      return game.discard.click()
    case 'steal':
      return game.steal.first().click()
    case 'trade_supply': {
      await button(page, t.game.screen.actions.trade).click()
      await page.getByRole('tab', { name: t.trade.tabs.supply, exact: true }).click()
      const option = (group: string) =>
        page.locator('label').filter({ has: page.locator(`input[name="${group}"]`) })
      await option('supply-give').nth(indexOf(move.give)).click()
      const swapFor = t.trade.supply.swapFor({ [move.give]: move.rate }, { [move.get]: 1 })
      const rate = option('supply-rate').filter({ hasText: String(move.rate) })
      if (await rate.first().isVisible()) await rate.first().click()
      await option('supply-get').nth(indexOf(move.get)).click()
      await button(page, swapFor).click()
      return
    }
    case 'expansion':
      return sail(page, move.move)
    default:
      throw new Error(`nobody here makes a ${move.type}`)
  }
}

/** Closes what a move leaves open. */
async function tidy(page: Page) {
  // By what is in the page: while a question over it closes, a sheet is there and has no role yet.
  const sheets = page.locator('[role="dialog"], [role="alertdialog"]').filter({ visible: true })
  const close = page.getByRole('button', { name: t.common.close, exact: true })
  await expect(async () => {
    const open = close.filter({ visible: true })
    if ((await open.count()) > 0) await open.last().click({ timeout: 2000 })
    await expect(sheets).toHaveCount(0, { timeout: 1000 })
  }).toPass({ timeout: 30_000 })
}

test('two people play Mareas by hand, with two bots', async ({ api, loginAs }) => {
  test.setTimeout(process.env.MAREAS_GAME ? 0 : 240_000)
  const [ana, luis] = [await registerUser(api), await createGuest(api)]
  const { room_id, code } = await createRoom(api, ana, { turn_seconds: null, bots: 'hard' })
  await joinRoom(api, luis, code)

  // The host chooses the expansion on the page, and everybody reads it.
  const [desk, phone] = [await loginAs(ana), await loginAs(luis)]
  await phone.setViewportSize({ width: 390, height: 844 })
  await desk.setViewportSize({ width: 1440, height: 900 })
  for (const page of [desk, phone]) await page.goto(`/sala/${room_id}`)
  await desk.locator('label').filter({ hasText: text.name }).first().click()
  await desk.getByLabel(text.scenario).selectOption(SCENARIO)
  const { name } = text.scenarios[SCENARIO]
  await expect(phone.getByText(`${text.name}: ${name}`)).toBeVisible()
  if (FOLDER)
    for (const [who, page] of [desk, phone].entries())
      await page.screenshot({ path: `${FOLDER}/0000-room-${who}.png`, fullPage: true })
  const headers = authHeaders(ana)
  await api.put(`/rooms/${room_id}/seats/2/bot`, { headers, data: {} })
  await api.put(`/rooms/${room_id}/seats/3/bot`, { headers, data: {} })
  await api.put(`/rooms/${room_id}/ready`, { headers: authHeaders(luis), data: { ready: true } })
  await button(desk, t.room.begin.action).click()
  for (const page of [desk, phone]) await expect(gamePage(page).board).toBeVisible()

  const pages = [desk, phone]
  for (const page of pages) page.setDefaultTimeout(30_000)
  const done: Record<string, number> = {}
  const advice = adviser(room_id)
  try {
    let made = 0
    let last = -1
    while (made < MOVES) {
      const { seq, phase, seat, move } = await advice.ask([0, 1])
      if (phase === 'finished') break
      if (seat === null || !move || seq === last) {
        // Somebody else is thinking: the next answer comes with their move.
        await expect.poll(async () => (await advice.ask([])).seq, { timeout: 60_000 }).not.toBe(seq)
        continue
      }
      const kind = move.type === 'expansion' ? move.move.move.type : move.type
      await test.step(`${made} ${seq}: seat ${seat} ${JSON.stringify(move)}`, async () => {
        await perform(pages[seat], move)
        // The server took it.
        await expect
          .poll(async () => (await advice.ask([])).seq, { timeout: 20_000 })
          .toBeGreaterThan(seq)
        await tidy(pages[seat])
      })
      last = seq
      made++
      done[kind] = (done[kind] ?? 0) + 1
      if (FOLDER && (made % 25 === 0 || done[kind] === 1))
        for (const [who, page] of pages.entries())
          await page.screenshot({
            path: `${FOLDER}/${String(made).padStart(4, '0')}-${kind}-${who}.png`,
          })
    }
    console.log(JSON.stringify({ scenario: SCENARIO, made, done }))
    if (process.env.MAREAS_GAME) {
      for (const page of pages) {
        await expect(page.getByRole('dialog').first()).toBeVisible()
        if (FOLDER) await page.screenshot({ path: `${FOLDER}/end-${pages.indexOf(page)}.png` })
      }
    }
    // Both pages show the same table: nobody has to load it again.
    const ships = (page: Page) =>
      gamePage(page)
        .board.locator('[data-piece^="ship-"]')
        .evaluateAll(all => all.map(one => one.dataset.piece))
    if (!process.env.MAREAS_GAME)
      await expect.poll(async () => String(await ships(phone))).toBe(String(await ships(desk)))
  } finally {
    advice.close()
  }
})
