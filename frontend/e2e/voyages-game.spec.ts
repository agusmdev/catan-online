/**
 * A game of Aguas sin nombre in real browsers: two people, one at a desk and one with a phone, and two
 * bots or more. Each person does by hand what the bot of the engine would do. CI plays the beginning.
 * A whole game to the end, for up to 6 seats, with pictures:
 *
 *   VOYAGES_GAME=whole_horizon VOYAGES_GAME_SEATS=6 VOYAGES_GAME_FOLDER=/tmp/game \
 *     bun run test:e2e e2e/voyages-game.spec.ts
 */
import { t } from '../src/i18n/es'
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
  type Page,
} from './fixtures'
import { actionBar, adviser, at, button, openShop, perform, put, tidy } from './support/by-hand'

const text = t.voyages
const { piece: words } = text
const SCENARIO = (process.env.VOYAGES_GAME ?? 'whole_horizon') as keyof typeof text.scenarios
const FOLDER = process.env.VOYAGES_GAME_FOLDER
const SEATS = Number(process.env.VOYAGES_GAME_SEATS ?? 4) as 4 | 5 | 6
/** Moves of the people in CI: the placement rounds and some turns. */
const MOVES = process.env.VOYAGES_GAME ? Infinity : 24

type OwnMove = Extract<Extract<Move, { type: 'expansion' }>['move'], { type: 'voyages' }>['move']

/** A place that begins with these words: one of several ships or raiders. */
const named = (page: Page, name: string) =>
  page.locator(`[data-target][aria-label^="${name}, "], [data-target][aria-label^="${name}. "]`)
const ship = (page: Page, number: number) => named(page, `${t.terms.voyager.title} ${number + 1}`)

/** Chooses which one, if the page asks: with a single one it does not. */
async function pickFirst(page: Page, which: ReturnType<typeof named>) {
  await expect(gamePage(page).places.first()).toBeAttached()
  if ((await which.count()) > 0) await which.press('Enter')
}

/** What a ship does where it is. With several ships or places the button has more words around these. */
async function act(page: Page, action: string, number: number, place: number) {
  const all = actionBar(page).getByRole('button', { name: new RegExp(action) })
  await expect(all.first()).toBeEnabled()
  const own = all.filter({ hasText: `${t.terms.voyager.title} ${number + 1}:` })
  await ((await own.count()) > 0 ? own : all).nth(place).click()
}

/** `targets`: what else could be chosen, in the order of the buttons. */
async function sail(page: Page, move: OwnMove, targets: number[]) {
  const start = async (confirm: string, name: string) => {
    await openShop(page)
    await button(page, t.hand.buy.offerNamed(confirm, name)).click()
  }
  const { here } = t.placing
  switch (move.type) {
    case 'place_ship':
      return put(page, `hex-${move.hex}`, here(words.ship.confirm))
    case 'build_wharf':
      await start(words.wharf.confirm, words.name.wharf)
      return put(page, `corner-${move.corner}`, here(words.wharf.confirm))
    case 'build_ship':
      await start(words.ship.confirm, words.name.ship)
      return put(page, `hex-${move.hex}`, here(words.ship.confirm))
    case 'load': {
      const { cargo } = move
      const name = cargo.type === 'crate' ? words.crateOf(cargo.resource) : words.name[cargo.type]
      const { confirm } = words.load(name)
      await start(confirm, name)
      const key = await ship(page, move.ship).getAttribute('data-target')
      return put(page, key ?? '', here(confirm))
    }
    case 'ask_nerevi': {
      await start(words.nerevi.confirm, words.name.nerevi)
      const key = await ship(page, move.ship).getAttribute('data-target')
      return put(page, key ?? '', here(words.nerevi.confirm))
    }
    case 'ask_tirrun':
      await start(words.tirrun.confirm, words.name.tirrun)
      return put(page, `hex-${move.hex}`, here(words.tirrun.confirm))
    case 'ask_oskani':
      await openShop(page)
      return button(page, text.shop.oskani.take(move.resource, move.ship + 1)).click()
    case 'ask_veluma':
      await openShop(page)
      return button(page, text.shop.veluma.take(move.resource)).click()
    case 'throw_away': {
      const opens = button(page, text.act.throwAway)
      if (!(await opens.first().isVisible())) await openShop(page)
      await opens.first().click()
      return button(page, text.act.overboard(move.ship + 1, move.cargo))
        .first()
        .click()
    }
    case 'sail':
      await button(page, text.act.sail).click()
      await pickFirst(page, ship(page, move.ship))
      return put(page, `hex-${move.hex}`, here(words.sail.confirm))
    case 'chart':
      await button(page, text.act.scout).click()
      await pickFirst(page, ship(page, move.ship))
      return put(page, `hex-${move.hex}`, here(words.scout.confirm))
    case 'found': {
      await button(page, text.act.found).click()
      const corner = at(page, `corner-${move.corner}`)
      await corner.press('Enter')
      const confirm = button(page, here(words.landing.confirm))
      // Of several ships that could found there, the page asks which.
      await expect(confirm.or(ship(page, move.ship)).first()).toBeAttached()
      if (!(await confirm.isVisible())) await ship(page, move.ship).press('Enter')
      return confirm.click()
    }
    case 'move_raider':
    case 'bring_fever': {
      if (move.type === 'move_raider')
        await pickFirst(page, named(page, words.raiderNamed(move.raider + 1)))
      await at(page, `hex-${move.hex}`).press('Enter')
      // The words are others where both can come.
      const all = [words.raider, words.fever, words.trouble].map(({ confirm }) => here(confirm))
      return page.getByRole('button', { name: new RegExp(`^(${all.join('|')})$`) }).click()
    }
    case 'raid':
      return actionBar(page)
        .getByRole('button', { name: /^Que robe a / })
        .nth(targets.indexOf(move.seat))
        .click()
    case 'storm': {
      const all = actionBar(page).getByRole('button', { name: new RegExp(`^${text.act.storm}`) })
      return all.nth(targets.indexOf(move.hex)).click()
    }
    case 'chase': {
      const numbered = text.act.chaseNumber(move.raider + 1)
      const all = actionBar(page).getByRole('button', { name: new RegExp(text.act.chase) })
      await expect(all.first()).toBeEnabled()
      const own = all.filter({ hasText: numbered })
      if ((await own.count()) === 0) return all.first().click()
      const byShip = own.filter({ hasText: `${t.terms.voyager.title} ${move.ship + 1}:` })
      return ((await byShip.count()) > 0 ? byShip : own).first().click()
    }
    default:
      return act(page, text.act[move.type], move.ship, targets.indexOf(move.hex))
  }
}

async function play(page: Page, move: Move, isFirstRound: boolean, targets: number[]) {
  if (move.type === 'place_settlement') {
    const { confirm } = isFirstRound ? words.firstWharf : words.home
    return put(page, `corner-${move.corner}`, t.placing.here(confirm))
  }
  if (move.type !== 'expansion') return perform(page, move)
  if (move.move.type !== 'voyages') throw new Error('not of this game')
  return sail(page, move.move.move, targets)
}

test('two people play Aguas sin nombre by hand, with two bots', async ({ api, loginAs }) => {
  test.setTimeout(process.env.VOYAGES_GAME ? 0 : 240_000)
  const [ana, luis] = [await registerUser(api), await createGuest(api)]
  const expansion = { type: 'voyages', scenario: SCENARIO } as const
  const { room_id, code } = await createRoom(api, ana, {
    expansion,
    turn_seconds: null,
    bots: 'hard',
    players: SEATS,
  })
  await joinRoom(api, luis, code)
  const [desk, phone] = [await loginAs(ana), await loginAs(luis)]
  const pages = [desk, phone]
  const picture = async (name: string) => {
    if (!FOLDER) return
    for (const [who, page] of pages.entries()) {
      await page.screenshot({ path: `${FOLDER}/${name}-${who}.png` })
    }
  }
  await desk.setViewportSize({ width: 1440, height: 900 })
  await phone.setViewportSize({ width: 390, height: 844 })
  for (const page of pages) await page.goto(`/sala/${room_id}`)
  await expect(phone.getByText(`${text.name}: ${text.scenarios[SCENARIO].name}`)).toBeVisible()
  await picture('0000-room')
  const headers = authHeaders(ana)
  for (let seat = 2; seat < SEATS; seat++)
    await api.put(`/rooms/${room_id}/seats/${seat}/bot`, { headers, data: {} })
  await api.put(`/rooms/${room_id}/ready`, { headers: authHeaders(luis), data: { ready: true } })
  await button(desk, t.room.begin.action).click()
  for (const page of pages) {
    await expect(gamePage(page).board).toBeVisible()
    page.setDefaultTimeout(30_000)
  }

  const done: Record<string, number> = {}
  const settled = new Set<number>()
  const advice = adviser(room_id)
  const now = async () => (await advice.ask([])).seq
  try {
    let made = 0
    while (made < MOVES) {
      const { seq, phase, seat, move, targets } = await advice.ask([0, 1])
      if (phase === 'finished') break
      if (seat === null || !move) {
        // A bot is thinking: the next answer comes with its move.
        await expect.poll(now, { timeout: 60_000 }).not.toBe(seq)
        continue
      }
      const kind = move.type === 'expansion' ? move.move.move.type : move.type
      await test.step(`${made} ${seq}: seat ${seat} ${JSON.stringify(move)}`, async () => {
        await play(pages[seat], move, !settled.has(seat), targets)
        // The page sent what the person meant, with its target. After a 7 the others discard at the same time.
        const made = () => advice.made(seq, seat)
        await expect.poll(made, { timeout: 20_000 }).not.toBeNull()
        expect(await made()).toEqual(move)
        await tidy(pages[seat])
      })
      if (kind === 'place_settlement') settled.add(seat)
      made++
      done[kind] = (done[kind] ?? 0) + 1
      if (made % 25 === 0 || done[kind] === 1) {
        await picture(`${String(made).padStart(4, '0')}-${kind}`)
      }
    }
    console.log(JSON.stringify({ scenario: SCENARIO, made, done }))
    if (process.env.VOYAGES_GAME) {
      for (const page of pages) await expect(page.getByRole('dialog').first()).toBeVisible()
      await picture('end')
      return
    }
    // Both pages show the same table: nobody has to load it again.
    const ships = (page: Page) =>
      gamePage(page)
        .board.locator('[data-piece^="ship-"]')
        .evaluateAll(all => all.map(one => one.dataset.piece))
    await expect.poll(async () => String(await ships(phone))).toBe(String(await ships(desk)))
  } finally {
    advice.close()
  }
})
