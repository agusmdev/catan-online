/**
 * The game screen of the expansion Voyages, on the page for developers: a position of a game that bots
 * played, with what each test needs put on known hexes. `sent` is what the app would send. The last
 * test is a real game, because it needs an answer of the server between two presses.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import {
  authHeaders,
  createGuest,
  expect,
  startGame,
  storeFinishedGame,
  test,
  type Page,
} from './fixtures'
import { openShop } from './support/by-hand'
import { frameOf } from './support/frame'
import { deal, readState } from './support/game-state'
import type { GameStatistics } from '../src/types/finished-game'

const root = fileURLToPath(new URL('../..', import.meta.url))
const load = (path: string) => JSON.parse(readFileSync(`${root}/${path}`, 'utf8'))
const read = (path: string) => load(`contracts/examples/${path}.json`)
const text = t.voyages

type Cargo = { type: 'settlers' | 'crew' | 'bloom' } | { type: 'crate'; resource: 'wheat' | 'wool' }
type Ship = { hex: number; cargo: Cargo[]; sailed: number }
type Cards = Record<string, number>

/** The parts of a view that this spec changes. */
interface View {
  seat: number
  own: { resources: Cards }
  public: {
    board: { hexes: object[] }
    buildings: ({ seat: number; piece: string } | null)[]
    supply: Record<string, string>
    phase: { type: string; turn: object; dice: number[] }
    players: { resource_cards: number }[]
    expansion: {
      game: {
        scenario: string
        players: { ships: Ship[]; favours: Cards; charts: number; crates: Cards }[]
        raiders: { hex: number | null; hoard: Cards }[]
        fevers: number[]
      }
    }
  }
}

/** The part of a stored state that the last test reads. */
interface Voyage {
  expansion: { game: { players: { ships: Ship[] }[] } }
}

const NONE: Cards = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }
const crate = (resource: 'wheat' | 'wool'): Cargo => ({ type: 'crate', resource })
/** The home land begins south of this hex. West, north-west and north-east of it are 7, 1 and 2. */
const COVE = 8
/** Home land beside it. */
const HOME = 16
const CORNERS = frameOf([6, 7, 8, 9, 8, 7, 6]).hexes
/** Between both and the next home hex. */
const COVE_CORNER = CORNERS[COVE].corners[3]
/** Where the cove, the sea at its west and the home land meet. */
const SHARED_CORNER = CORNERS[COVE].corners[4]

/**
 * Seat 0 has the turn and only these ships, on a sea where nothing is left to chart. Nobody holds
 * anything else that a test does not say.
 */
function sea(...ships: Partial<Ship>[]): View {
  const view: View = load('frontend/src/features/expansions/voyages/dev/small.json')
  const { board, buildings, expansion } = view.public
  const { game } = expansion
  board.hexes = board.hexes.map(hex =>
    ['uncharted', 'den', 'village'].includes((hex as { type: string }).type) ? { type: 'sea' } : hex
  )
  // What stood on a coast that is gone.
  buildings.fill(null)
  for (const player of game.players) {
    player.ships = []
    player.favours = { nerevi: 0, oskani: 0, veluma: 0, tirrun: 0 }
  }
  game.players[view.seat].ships = ships.map(ship => ({ hex: COVE, cargo: [], sailed: 0, ...ship }))
  game.raiders = [{ hex: null, hoard: NONE }]
  game.fevers = []
  return view
}

/** The same with these cards in the hand. */
function holding(view: View, cards: Cards): View {
  view.own.resources = { ...NONE, ...cards }
  const total = Object.values(cards).reduce((sum, count) => sum + count, 0)
  view.public.players[view.seat].resource_cards = total
  return view
}

/** The same after a 7. */
function inTrouble(view: View, phase: object): View {
  const { turn, dice } = view.public.phase
  const own = { type: 'voyages', phase: { dice, ...phase } }
  Object.assign(view.public, { phase: { type: 'expansion', turn, phase: own } })
  return view
}

/** Opens the screen of the player whose view this is. */
async function open(page: Page, view: View) {
  const snapshot = read('socket/ServerMessage/seat_snapshot')
  const { game_id, players, clocks } = snapshot
  const message = {
    ...snapshot,
    view,
    players: players.slice(0, view.public.players.length),
    clocks: { ...clocks, seats: [] },
    recent: [],
  }
  const script = [
    { type: 'token', token: 'one' },
    { type: 'follow', target: { type: 'game', game_id } },
    { type: 'opened' },
    { type: 'message', message: read('socket/ServerMessage/welcome') },
    { type: 'message', message },
  ]
  await page.goto('/dev/partida')
  await page.getByLabel(t.connection.dev.script).fill(JSON.stringify(script))
  await page.getByRole('button', { name: t.connection.dev.show }).click()
}

/** The last move that went out, without what wraps those of an expansion. */
const lastMove = async (page: Page) => {
  const sent = JSON.parse((await page.getByTestId('sent').textContent()) ?? '[]')
  return sent.filter(({ type }: { type: string }) => type === 'move').at(-1)?.move.move?.move
}

const press = (page: Page, name: string) =>
  page.getByRole('button', { name, exact: true }).first().click()
/** Takes a row of that panel. */
const take = (page: Page, confirm: string, name: string) =>
  press(page, t.hand.buy.offerNamed(confirm, name))
const place = (page: Page, confirm: string) => press(page, t.placing.here(confirm))

/** Chooses a place on the board with the keyboard, which a person who does not see it uses too. */
async function choose(page: Page, at: string) {
  await page.locator(`[data-target="${at}"]`).focus()
  await page.keyboard.press('Enter')
}

test('a ship sails in the turn, beside building and trading', async ({ page }) => {
  await open(page, sea({}))
  await expect(page.getByRole('button', { name: t.status.turn.end })).toBeVisible()
  await press(page, text.act.sail)
  // There is only one, so nobody asks which.
  await expect(page.getByText(text.piece.sail.ask)).toBeVisible()
  await choose(page, 'hex-10')
  await place(page, text.piece.sail.confirm)
  await expect.poll(() => lastMove(page)).toEqual({ type: 'sail', ship: 0, hex: 10 })
})

test('of two ships the player chooses one first, and hears what each carries', async ({ page }) => {
  await open(page, sea({ cargo: [crate('wool')] }, { hex: 10 }))
  await press(page, text.act.sail)
  await expect(page.getByText(text.piece.fleet.ask)).toBeVisible()
  const named = text.piece.shipNamed(1, [{ type: 'crate', resource: 'wool' }])
  await expect(page.getByRole('button', { name: new RegExp(`^${named}`) })).toBeAttached()
  await choose(page, 'hex-10')
  await expect(page.getByText(text.piece.sail.ask)).toBeVisible()
  await choose(page, 'hex-11')
  await place(page, text.piece.sail.confirm)
  await expect.poll(() => lastMove(page)).toEqual({ type: 'sail', ship: 1, hex: 11 })
})

test('a ship charts the hex that the player chooses', async ({ page }) => {
  const view = sea({}, { hex: 47 })
  view.public.board.hexes[1] = { type: 'uncharted' }
  view.public.board.hexes[2] = { type: 'uncharted' }
  await open(page, view)
  await press(page, text.act.scout)
  await expect(page.getByText(text.piece.scout.ask)).toBeVisible()
  // Who does not see the board tells them apart by their place.
  for (const [hex, place] of [[1, 2] as const, [2, 3] as const]) {
    const name = new RegExp(`^${text.hex.uncharted}, fila 1, hexágono ${place}, al `)
    await expect(page.locator(`[data-target="hex-${hex}"]`)).toHaveAccessibleName(name)
  }
  await choose(page, 'hex-2')
  await place(page, text.piece.scout.confirm)
  await expect.poll(() => lastMove(page)).toEqual({ type: 'chart', ship: 0, hex: 2 })
  // With too much on board there is nothing to press.
  const laden = sea({ cargo: [crate('wool'), crate('wool'), crate('wool')] })
  laden.public.board.hexes[1] = { type: 'uncharted' }
  await open(page, laden)
  await expect(page.getByRole('button', { name: text.act.sail, exact: true })).toBeVisible()
  await expect(page.getByRole('button', { name: text.act.scout, exact: true })).toHaveCount(0)
})

test('a ship that has used up its range cannot sail', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, sea({ sailed: 4, cargo: [crate('wool'), crate('wool')] }))
  await expect(page.getByRole('button', { name: text.act.sail, exact: true })).toBeDisabled()
  await expect(page.getByText(text.guide.range(0))).toBeVisible()
})

test('of two ships that can found on one corner, the player says which', async ({ page }) => {
  const settlers: Cargo[] = [{ type: 'settlers' }]
  await open(page, sea({ hex: 7, cargo: settlers }, { hex: COVE, cargo: settlers }))
  await press(page, text.act.found)
  // Both ships touch this one, so the page asks which goes ashore.
  await choose(page, `corner-${SHARED_CORNER}`)
  await expect(page.getByText(text.piece.founder.ask)).toBeVisible()
  await choose(page, 'hex-7')
  await place(page, text.piece.founder.confirm)
  await expect.poll(() => lastMove(page)).toMatchObject({ type: 'found', ship: 0 })
})

test('settlers go ashore with a button of their own, also from a ship without range', async ({
  page,
}) => {
  await open(page, sea({ cargo: [{ type: 'settlers' }], sailed: 4 }))
  await expect(page.getByRole('button', { name: text.act.sail, exact: true })).toBeDisabled()
  await press(page, text.act.found)
  await expect(page.getByText(text.piece.landing.ask)).toBeVisible()
  await choose(page, `corner-${COVE_CORNER}`)
  await place(page, text.piece.landing.confirm)
  await expect.poll(() => lastMove(page)).toEqual({ type: 'found', ship: 0, corner: COVE_CORNER })
})

test('two raiders have numbers, and their hoards say where they are', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  const view: View = load('frontend/src/features/expansions/voyages/dev/large.json')
  view.public.expansion.game.raiders = [
    { hex: null, hoard: { ...NONE, wood: 1 } },
    { hex: null, hoard: { ...NONE, ore: 2 } },
  ]
  await open(page, view)
  for (const number of [1, 2])
    await expect(page.getByText(text.piece.raiderNamed(number), { exact: true })).toBeVisible()
})

test('two villages beside one ship have a button each, with where they lie', async ({ page }) => {
  const view = sea({ cargo: [crate('wheat')] })
  view.public.board.hexes[1] = { type: 'village', people: 'nerevi', wants: 'wheat' }
  view.public.board.hexes[7] = { type: 'village', people: 'veluma', wants: 'wheat' }
  await open(page, view)
  const west = text.act.at(text.act.give_crate, t.board.towards('w'))
  const north = text.act.at(text.act.give_crate, t.board.towards('nw'))
  await expect(page.getByRole('button', { name: north })).toBeVisible()
  await press(page, west)
  await expect.poll(() => lastMove(page)).toEqual({ type: 'give_crate', ship: 0, hex: 7 })
})

test('a den is stormed with more crews than it has, by all ships beside it', async ({ page }) => {
  const crews = (count: number): Cargo[] => Array(count).fill({ type: 'crew' })
  const den = { type: 'den', terrain: 'hills', number: 5, holder: 1, crews: 2 }
  const weak = sea({ cargo: crews(2) })
  weak.public.board.hexes[1] = den
  await open(page, weak)
  await expect(page.getByRole('button', { name: text.act.sail })).toBeVisible()
  await expect(page.getByRole('button', { name: text.act.storm })).toHaveCount(0)

  const strong = sea({ cargo: crews(2) }, { hex: 7, cargo: crews(1) })
  strong.public.board.hexes[1] = den
  await open(page, strong)
  await press(page, text.act.storm)
  await expect.poll(() => lastMove(page)).toEqual({ type: 'storm', hex: 1 })
})

test('a bloom cures the hex with the fever', async ({ page }) => {
  const view = sea({ cargo: [{ type: 'bloom' }] })
  view.public.expansion.game.scenario = 'watchfires'
  view.public.expansion.game.fevers = [HOME]
  await open(page, view)
  await press(page, text.act.cure)
  await expect.poll(() => lastMove(page)).toEqual({ type: 'cure', ship: 0, hex: HOME })
})

test('who drives off a raider reads what is in its hoard', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  const view = sea({ cargo: [{ type: 'crew' }] })
  const hoard = { ...NONE, wool: 2, ore: 1 }
  view.public.expansion.game.raiders = [{ hex: 7, hoard }]
  await open(page, view)
  await expect(page.getByText(`${text.guide.hoard(hoard)}.`, { exact: true })).toBeAttached()
  await press(page, text.act.chase)
  await expect.poll(() => lastMove(page)).toEqual({ type: 'chase', ship: 0, raider: 0 })
})

test.describe('favours', () => {
  /** All four peoples owe one. */
  function owed(ship: Partial<Ship> = {}): View {
    const view = sea(ship)
    view.public.expansion.game.players[view.seat].favours = {
      nerevi: 1,
      oskani: 1,
      veluma: 1,
      tirrun: 1,
    }
    return view
  }

  test('the Veluma give two cards of the choice of the player', async ({ page }) => {
    const view = owed()
    view.public.supply.wool = 'none'
    await open(page, view)
    await openShop(page)
    await expect(page.getByRole('button', { name: text.shop.empty(['wool']) })).toBeDisabled()
    await press(page, text.shop.veluma.take('ore'))
    await expect.poll(() => lastMove(page)).toEqual({ type: 'ask_veluma', resource: 'ore' })
  })

  test('the Oskani load a crate far from home', async ({ page }) => {
    await open(page, owed())
    await openShop(page)
    await press(page, text.shop.oskani.take('wheat', 1))
    await expect
      .poll(() => lastMove(page))
      .toEqual({ type: 'ask_oskani', ship: 0, resource: 'wheat' })
  })

  test('without room there is no crate, and the panel says why', async ({ page }) => {
    await open(page, owed({ cargo: [{ type: 'settlers' }, { type: 'crew' }] }))
    await openShop(page)
    await expect(page.getByText(text.shop.noRoom)).toBeVisible()
  })

  test('a favour that was just earned waits for the next turn, and the panel says so', async ({
    page,
  }) => {
    const view = owed({ sailed: 2 })
    view.public.expansion.game.players[view.seat].favours.nerevi = 2
    await open(page, view)
    await openShop(page)
    await expect(page.getByText(text.piece.needs.fresh)).toBeVisible()
    const { confirm } = text.piece.nerevi
    const row = t.hand.buy.offerNamed(confirm, text.piece.name.nerevi)
    await expect(page.getByRole('button', { name: row })).toBeDisabled()
  })

  test('in the turn of another player the panel says when each favour can be used', async ({
    page,
  }) => {
    const view = owed()
    view.public.expansion.game.players[view.seat].favours.veluma = 2
    Object.assign(view.public.phase.turn, { active: (view.seat + 1) % 3 })
    await open(page, view)
    await openShop(page)
    // That of the Oskani is ready. That of the Veluma was earned a moment ago.
    await expect(page.getByText(text.shop.soon)).toHaveCount(1)
    await expect(page.getByText(text.shop.notNow)).toHaveCount(1)
  })

  test('the Nerevi make a ship sail anew', async ({ page }) => {
    await open(page, owed({ sailed: 6 }))
    await openShop(page)
    await take(page, text.piece.nerevi.confirm, text.piece.name.nerevi)
    await choose(page, `hex-${COVE}`)
    await place(page, text.piece.nerevi.confirm)
    await expect.poll(() => lastMove(page)).toEqual({ type: 'ask_nerevi', ship: 0 })
  })

  test('the Tirrun chart a hex that no ship touches', async ({ page }) => {
    const view = owed()
    view.public.board.hexes[50] = { type: 'uncharted' }
    await open(page, view)
    await openShop(page)
    await take(page, text.piece.tirrun.confirm, text.piece.name.tirrun)
    await choose(page, 'hex-50')
    await place(page, text.piece.tirrun.confirm)
    await expect.poll(() => lastMove(page)).toEqual({ type: 'ask_tirrun', hex: 50 })
  })
})

test('after a 7 the player chooses between a raider and a fever', async ({ page }) => {
  const view = inTrouble(sea({ hex: 47 }), { type: 'trouble' })
  view.public.expansion.game.scenario = 'watchfires'
  await open(page, view)
  await expect(page.getByText(text.piece.trouble.ask)).toBeVisible()
  // The bar stays as it is while the robber is moved: its buttons are there, and wait.
  await expect(page.getByRole('button', { name: t.game.screen.actions.build })).toBeDisabled()
  await choose(page, `hex-${HOME}`)
  await place(page, text.piece.trouble.confirm)
  await expect.poll(() => lastMove(page)).toEqual({ type: 'bring_fever', hex: HOME })
  await open(page, view)
  await choose(page, `hex-${COVE}`)
  await place(page, text.piece.trouble.confirm)
  await expect.poll(() => lastMove(page)).toEqual({ type: 'move_raider', raider: 0, hex: COVE })
})

test('the player chooses whom the raider robs', async ({ page }) => {
  await open(page, inTrouble(sea({}), { type: 'raid', raider: 0, targets: [1, 3] }))
  const buttons = page.getByRole('button', { name: /^Que robe a / })
  await expect(buttons).toHaveCount(2)
  await buttons.last().click()
  await expect.poll(() => lastMove(page)).toEqual({ type: 'raid', seat: 3 })
})

test('the panel for building has what this game has, and says what a piece needs', async ({
  page,
}) => {
  await open(page, holding(sea({}), { wood: 3, brick: 3, wool: 3, wheat: 3, ore: 3 }))
  await openShop(page)
  const { name, needs } = text.piece
  for (const piece of [name.wharf, name.ship, name.settlers, name.crew]) {
    await expect(page.getByText(piece, { exact: true })).toBeVisible()
  }
  await expect(page.getByText(needs.wharf)).toBeVisible()
  await expect(page.getByText(needs.berth)).toBeVisible()
  await expect(page.getByText(t.hand.buy.item('city'), { exact: true })).toHaveCount(0)
  await expect(page.getByText(t.hand.buy.item('development'), { exact: true })).toHaveCount(0)
})

test('nobody is offered crews where they are of no use', async ({ page }) => {
  const view = sea({})
  view.public.expansion.game.scenario = 'first_light'
  view.public.expansion.game.raiders = []
  await open(page, view)
  await openShop(page)
  await expect(page.getByText(text.piece.name.settlers, { exact: true })).toBeVisible()
  await expect(page.getByText(text.piece.name.crew, { exact: true })).toHaveCount(0)
})

test('no panel speaks of cards that this game does not have, and the longest road is there', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, sea({}))
  await expect(page.getByRole('region', { name: t.board.label })).toBeVisible()
  await expect(page.locator('[data-bank="deck"]')).toHaveCount(0)
  await page.getByRole('button', { name: t.status.player.details('Bruno') }).click()
  const details = page.getByRole('dialog')
  await expect(details.getByText(t.status.details.longestRoute, { exact: true })).toBeVisible()
  await expect(details.getByText(t.status.details.knights, { exact: true })).toHaveCount(0)
  await expect(details.getByText(new RegExp(t.terms.city.many))).toHaveCount(0)
})

test('the state of the game says how far each mission is and what each ship carries', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  const view = sea({ cargo: [crate('wheat')], sailed: 2 })
  view.public.board.hexes[1] = { type: 'den', terrain: 'hills', number: 5, holder: 0, crews: 1 }
  view.public.board.hexes[2] = { type: 'den', terrain: 'hills', number: 6, holder: null, crews: 2 }
  view.public.expansion.game.players[0].crates = { nerevi: 2, oskani: 0, veluma: 1, tirrun: 0 }
  await open(page, view)
  await expect(page.getByRole('heading', { name: text.guide.fleet })).toBeVisible()
  await expect(page.getByText(text.missions.trust.name, { exact: true })).toBeVisible()
  // Of a mission that the scenario does not have, nothing.
  await expect(page.getByText(text.missions.cures.name, { exact: true })).toHaveCount(0)
  const load = [{ type: 'crate', resource: 'wheat' }] as const
  await expect(page.getByText(`${text.guide.hold([...load])}.`, { exact: true })).toBeAttached()
  await expect(page.getByText(text.guide.range(3))).toBeVisible()
  const { trust, dens } = text.guide.progress
  await expect(page.getByText(`Ana (azul): ${trust(2, 4)}.`)).toHaveCount(1)
  await expect(page.getByText(`Ana (azul): ${dens(1, 2)}.`)).toHaveCount(1)
})

test('cargo goes overboard only after a second press', async ({ page }) => {
  await open(page, sea({ cargo: [crate('wheat')] }))
  await openShop(page)
  const wheat = page.getByRole('button', {
    name: text.act.overboard(1, { type: 'crate', resource: 'wheat' }),
  })
  await expect(wheat).toBeHidden()
  await press(page, text.act.throwAway)
  await expect(wheat).toBeVisible()
  expect(await lastMove(page)).toBeUndefined()
  await wheat.click()
  await expect
    .poll(() => lastMove(page))
    .toEqual({ type: 'throw_away', ship: 0, cargo: { type: 'crate', resource: 'wheat' } })
})

test('who does not see the board reads where ships, garrisons, fevers and raiders are', async ({
  page,
}) => {
  const view = sea({ cargo: [{ type: 'crew' }, { type: 'crew' }] })
  view.public.board.hexes[0] = { type: 'den', terrain: 'hills', number: 8, holder: 2, crews: 2 }
  view.public.expansion.game.fevers = [HOME]
  view.public.expansion.game.raiders = [{ hex: 47, hoard: { ...NONE, ore: 1 } }]
  await open(page, view)
  const board = page.getByRole('region', { name: t.board.label })
  const colour = t.status.player.colour
  const crews = [{ type: 'crew' }, { type: 'crew' }] as const
  const where = text.board.ship(colour.blue, 1, 'PLACE', [...crews]).split('PLACE')
  await expect(board.getByText(where[0])).toContainText(where[1])
  // Hex 0 begins the first row.
  const row = t.board.description.row(1, [text.hex.den(8, 'hills', 2, true)]).slice(0, -1)
  await expect(board.getByText(row)).toHaveCount(1)
  const garrison = text.board.garrison('', colour.orange, 2)
  await expect(board.getByText(garrison)).toHaveCount(1)
  await expect(board.getByText(new RegExp(`^${t.terms.fever.title} en `))).toHaveCount(1)
  const raider = board.getByText(new RegExp(`^${t.terms.raider.title}: `))
  await expect(raider).toContainText(text.guide.hoard({ ...NONE, ore: 1 }))
})

test.describe('on the 3D table', () => {
  test.use({ boardView: 'low', viewport: { width: 390, height: 844 } })

  test('a player builds a ship', async ({ page }) => {
    test.setTimeout(150_000)
    await page.emulateMedia({ reducedMotion: 'reduce' })
    const view = holding(sea(), { wood: 2, wool: 1 })
    view.public.expansion.game.scenario = 'watchfires'
    view.public.buildings[COVE_CORNER] = { seat: view.seat, piece: 'wharf' }
    // All that this expansion puts on the table: without one of its models it would not be laid.
    view.public.expansion.game.fevers = [HOME]
    view.public.board.hexes[1] = { type: 'den', terrain: 'hills', number: 5, holder: 1, crews: 2 }
    view.public.expansion.game.raiders = [{ hex: 47, hoard: NONE }]
    await open(page, view)
    // Nothing is offered yet, so the flat board makes room as soon as the table is laid.
    await expect(page.locator('canvas')).toBeVisible({ timeout: 90_000 })
    await openShop(page)
    const { ship, name } = text.piece
    await take(page, ship.confirm, name.ship)
    await expect(page.getByText(ship.ask)).toBeVisible()
    await choose(page, `hex-${COVE}`)
    await place(page, ship.confirm)
    await expect.poll(() => lastMove(page)).toEqual({ type: 'build_ship', hex: COVE })
    const board = page.getByRole('region', { name: t.board.label })
    // This game has no robber, and the table does not speak of one.
    await expect(board).not.toContainText(t.board.description.blocked(''))
  })
})

test('in a real game a second tap throws nothing more overboard', async ({ api, loginAs }) => {
  const users = await Promise.all([createGuest(api), createGuest(api), createGuest(api)])
  const game = await startGame(api, users, 'variable', {
    expansion: { type: 'voyages', scenario: 'first_light' },
  })
  const cargoOf = () =>
    (readState(game) as unknown as Voyage).expansion.game.players[0].ships.map(ship => ship.cargo)
  deal(game, state => {
    const none = { knight: 0, victory_point: 0, road_building: 0, year_of_plenty: 0, monopoly: 0 }
    const turn = { number: 1, first: 0, active: 0, development_played: false, bought: none }
    state.phase = { type: 'main', turn, dice: [2, 3], trade: { offer: null, proposals: [] } }
    const { ships } = (state as unknown as Voyage).expansion.game.players[0]
    // Two of the same: after the first one is gone, the button of the other has the same words.
    ships.push({ hex: COVE, cargo: [crate('wool'), crate('wool')], sailed: 0 })
  })
  const page = await loginAs(users[0])
  await page.goto(`/partida/${game}`)
  await openShop(page)
  await press(page, text.act.throwAway)
  const wool = page.getByRole('button', {
    name: text.act.overboard(1, { type: 'crate', resource: 'wool' }),
  })
  await wool.scrollIntoViewIfNeeded()
  const box = await wool.boundingBox()
  if (!box) throw new Error('no button')
  const at = [box.x + box.width / 2, box.y + box.height / 2] as const
  // Taps on the same spot until the server has answered the first one and the button is a new one.
  await page.mouse.click(...at)
  await expect
    .poll(
      async () => {
        await page.mouse.click(...at)
        return cargoOf()
      },
      { intervals: [60] }
    )
    .toEqual([[crate('wool')]])
  for (let tap = 0; tap < 3; tap++) await page.mouse.click(...at)
  // The server takes moves in order: when the turn is over, what the taps sent is stored too.
  await page.keyboard.press('Escape')
  await press(page, t.status.turn.end)
  await expect.poll(() => readState(game).phase.turn?.active).toBe(1)
  expect(cargoOf()).toEqual([[crate('wool')]])
})

test('a finished game shows its numbers, and its replay the ships of the last move', async ({
  api,
  loginAs,
}) => {
  const ana = await createGuest(api)
  const expansion = { type: 'voyages', scenario: 'whole_horizon' } as const
  const id = await storeFinishedGame(api, [ana, null, null], { expansion })
  const headers = authHeaders(ana)
  const read = async (path: string) => (await api.get(`/games/${id}/${path}`, { headers })).json()
  const { seats } = (await read('statistics')) as GameStatistics
  expect(seats.some(({ points }) => points.expansion > 0)).toBe(true)
  const { last_seq } = (await read('replay')) as { last_seq: number }
  const { steps } = (await read(`replay?from_seq=${last_seq}`)) as { steps: { view: View }[] }
  const fleet = steps[0].view.public.expansion.game.players.flatMap(({ ships }) => ships)

  const page = await loginAs(ana)
  await page.goto(`/partida/${id}/resumen`)
  for (const { points } of seats) {
    await expect(page.getByText(t.end.standings.sources(points)).first()).toBeVisible()
  }
  await page.goto(`/partida/${id}/repeticion`)
  const board = page.getByRole('region', { name: t.board.label })
  await expect(board).toBeVisible()
  const ships = board.getByText(new RegExp(`^${t.terms.voyager.title} \\d `))
  await expect(ships).toHaveCount(0)
  await page.keyboard.press('End')
  await expect(ships).toHaveCount(fleet.length)
})
