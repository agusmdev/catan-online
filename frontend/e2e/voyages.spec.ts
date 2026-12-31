/**
 * The game screen of the expansion Voyages, on the page for developers, with the examples of the
 * contracts: real positions of games that bots played. `sent` is what the app would send.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import { test, expect, type Page } from './fixtures'

const contracts = fileURLToPath(new URL('../../contracts/examples', import.meta.url))
const read = (path: string) => JSON.parse(readFileSync(`${contracts}/${path}.json`, 'utf8'))
const text = t.voyages

/** The parts of a view that this spec changes. */
interface View {
  seat: number
  own: { resources: Record<string, number> }
  public: {
    rules_version: number
    board: { hexes: object[] }
    supply: Record<string, string>
    players: object[]
    expansion: {
      game: {
        players: { silver: number; ships: { hex: number; cargo: object[] }[] }[]
        cards_bought: number
      }
    }
  }
}
const viewOf = (example: number): View => read(`engine/View/voyages_${example}`)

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

/** The last move that went out, and the same without what wraps those of an expansion. */
const sentMove = async (page: Page) => {
  const sent = JSON.parse((await page.getByTestId('sent').textContent()) ?? '[]')
  return sent.filter(({ type }: { type: string }) => type === 'move').at(-1)?.move
}
const lastMove = async (page: Page) => (await sentMove(page))?.move.move

/** Seat 2 builds, with a ship at sea and this much silver. */
function building(silver: number, bought = 0): View {
  const view = viewOf(4)
  const { game } = view.public.expansion
  game.players[view.seat].silver = silver
  game.cards_bought = bought
  return view
}

test('silver buys a card of the choice of the player', async ({ page }) => {
  await open(page, building(3))
  await expect(page.getByText(`${text.shop.have(3)}.`).first()).toBeAttached()
  await page.getByRole('button', { name: t.game.screen.actions.build }).click()
  await page.getByRole('button', { name: text.shop.buy('wool', 2) }).click()
  await expect.poll(() => lastMove(page)).toEqual({ type: 'buy_card', resource: 'wool' })
})

for (const [what, view, reason] of [
  ['with too little silver', building(1), text.shop.missing(1)],
  ['after two cards', building(5, 2), text.shop.noMore(2)],
] as const) {
  test(`the shop says why nothing can be bought ${what}`, async ({ page }) => {
    await open(page, view)
    await page.getByRole('button', { name: t.game.screen.actions.build }).click()
    await expect(page.getByText(reason)).toBeVisible()
    await expect(page.getByRole('button', { name: text.shop.buy('wool', 2) })).toBeHidden()
  })
}

test('the voyage starts with a button beside the end of the turn', async ({ page }) => {
  await open(page, building(0))
  await expect(page.getByRole('button', { name: t.status.turn.end })).toBeVisible()
  await page.getByRole('button', { name: text.act.set_sail }).click()
  await expect.poll(() => lastMove(page)).toEqual({ type: 'set_sail' })
})

test('a ship gets a fair wind for silver', async ({ page }) => {
  await open(page, viewOf(7))
  await page.getByRole('button', { name: text.act.fair_wind }).click()
  await expect.poll(() => lastMove(page)).toEqual({ type: 'fair_wind', ship: 1 })
})

test('the shop says which card the supply does not have', async ({ page }) => {
  const view = building(3)
  view.public.supply.wool = 'none'
  await open(page, view)
  await page.getByRole('button', { name: t.game.screen.actions.build }).click()
  await expect(page.getByText(text.shop.empty(['wool']))).toBeVisible()
  await expect(page.getByRole('button', { name: text.shop.empty(['wool']) })).toBeDisabled()
  await expect(page.getByRole('button', { name: text.shop.buy('ore', 2) })).toBeEnabled()
})

test('without the rules engine a player can still end the turn at sea', async ({ page }) => {
  // The browser has no rules of this version.
  const view = viewOf(7)
  view.public.rules_version = 0
  await open(page, view)
  await expect(page.getByText(t.game.screen.noRules.text)).toBeVisible()
  await page.getByRole('button', { name: t.status.turn.end }).click()
  await expect.poll(() => sentMove(page)).toEqual({ type: 'end_turn' })
})

test('the turn can end during the voyage', async ({ page }) => {
  await open(page, viewOf(7))
  await page.getByRole('button', { name: t.status.turn.end }).click()
  await expect.poll(() => sentMove(page)).toEqual({ type: 'end_turn' })
})

test('two villages beside one ship have a button each, with where they lie', async ({ page }) => {
  // Two villages that want what the ship of the player carries, at its east and at its west.
  const view = viewOf(7)
  const { board, expansion } = view.public
  const hex = expansion.game.players[view.seat].ships[1].hex
  for (const [side, people] of [
    [1, 'nerevi'],
    [-1, 'veluma'],
  ] as const) {
    board.hexes[hex + side] = { type: 'village', people, wants: 'wheat' }
  }
  await open(page, view)
  for (const side of ['e', 'w'] as const) {
    const name = text.act.at(text.act.give_crate, t.board.towards(side))
    await expect(page.getByRole('button', { name })).toBeVisible()
  }
  const west = text.act.at(text.act.give_crate, t.board.towards('w'))
  await page.getByRole('button', { name: west }).click()
  await expect.poll(() => lastMove(page)).toEqual({ type: 'give_crate', ship: 1, hex: hex - 1 })
})

test('the player chooses whom the raider robs', async ({ page }) => {
  await open(page, viewOf(8))
  const buttons = page.getByRole('button', { name: /^Robar a / })
  await expect(buttons).toHaveCount(3)
  await buttons.last().click()
  await expect.poll(() => lastMove(page)).toEqual({ type: 'raid', seat: 3 })
})

/** Chooses a place on the board with the keyboard, which a person who does not see it uses too. */
async function choose(page: Page, place: string) {
  await page.locator(`[data-target="${place}"]`).focus()
  await page.keyboard.press('Enter')
}

test('a ship sails to the hex that the player chooses', async ({ page }) => {
  await open(page, viewOf(7))
  // Only ship 1 can go on, so nobody asks which.
  await expect(page.getByText(text.piece.sail.ask)).toBeVisible()
  await choose(page, 'hex-28')
  await page.getByRole('button', { name: t.placing.here(text.piece.sail.confirm) }).click()
  await expect.poll(() => lastMove(page)).toEqual({ type: 'sail', ship: 1, hex: 28 })
})

test.describe('on the 3D table', () => {
  test.use({ boardView: 'low', viewport: { width: 390, height: 844 } })

  test('a player builds a ship', async ({ page }) => {
    test.setTimeout(150_000)
    await page.emulateMedia({ reducedMotion: 'reduce' })
    const view = viewOf(2)
    // With the ore that they hold. The engine refuses a view that miscounts the hand.
    Object.assign(view.own.resources, { wood: 1, wool: 1 })
    Object.assign(view.public.players[view.seat], { resource_cards: 3 })
    await open(page, view)
    // Nothing is offered yet, so the flat board makes room as soon as the table is laid.
    await expect(page.locator('canvas')).toBeVisible({ timeout: 90_000 })
    await page.getByRole('button', { name: t.game.screen.actions.build }).click()
    const { ship, name } = text.piece
    await page
      .getByRole('button', { name: t.hand.buy.offerNamed(ship.confirm, name.ship), exact: true })
      .click()
    await expect(page.getByText(ship.ask)).toBeVisible()
    await choose(page, 'hex-7')
    await page.getByRole('button', { name: t.placing.here(ship.confirm) }).click()
    await expect.poll(() => lastMove(page)).toEqual({ type: 'build_ship', hex: 7 })
    // This game has no robber, and the table does not speak of one.
    const board = page.getByRole('region', { name: t.board.label })
    await expect(board).not.toContainText(t.board.description.blocked(''))
  })
})

test('the panel for building has what this game has, and says what a piece needs', async ({
  page,
}) => {
  const view = building(0)
  Object.assign(view.own.resources, { wood: 3, brick: 3, wool: 3, wheat: 3, ore: 3 })
  await open(page, view)
  await page.getByRole('button', { name: t.game.screen.actions.build }).click()
  const { name, needs } = text.piece
  for (const piece of [name.wharf, name.ship, name.settlers, name.crew]) {
    await expect(page.getByText(piece, { exact: true })).toBeVisible()
  }
  await expect(page.getByText(needs.wharf)).toBeVisible()
  await expect(page.getByText(t.hand.buy.item('city'), { exact: true })).toHaveCount(0)
  await expect(page.getByText(t.hand.buy.item('development'), { exact: true })).toHaveCount(0)
})

test('of two ships that can found on one corner, the player says which', async ({ page }) => {
  const view = viewOf(7)
  const { ships } = view.public.expansion.game.players[view.seat]
  for (const [ship, hex] of [
    [0, 7],
    [1, 8],
  ]) {
    ships[ship] = { hex, cargo: [{ type: 'settlers' }] }
  }
  await open(page, view)
  await choose(page, 'corner-30')
  await expect(page.getByText(text.piece.founder.ask)).toBeVisible()
  const named = text.piece.shipNamed(1, [{ type: 'settlers' }])
  await expect(page.getByRole('button', { name: new RegExp(`^${named}`) })).toBeAttached()
  await choose(page, 'hex-7')
  await page.getByRole('button', { name: t.placing.here(text.piece.founder.confirm) }).click()
  await expect.poll(() => lastMove(page)).toEqual({ type: 'found', ship: 0, corner: 30 })
})

test('no panel speaks of cards and cities that this game does not have', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, viewOf(7))
  await expect(page.getByRole('region', { name: t.board.label })).toBeVisible()
  await expect(page.locator('[data-bank="deck"]')).toHaveCount(0)
  await page.getByRole('button', { name: t.status.player.details('Bruno') }).click()
  const details = page.getByRole('dialog')
  await expect(details.getByText(t.status.details.left, { exact: true })).toBeVisible()
  await expect(details.getByText(t.status.details.knights, { exact: true })).toHaveCount(0)
  await expect(details.getByText(new RegExp(t.terms.city.many))).toHaveCount(0)
})

test('the state of the game says how far each mission is and what each ship carries', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, viewOf(7))
  await expect(page.getByRole('heading', { name: text.guide.fleet })).toBeVisible()
  await expect(page.getByText(text.missions.trust.name, { exact: true })).toBeVisible()
  // Of a mission that the scenario does not have, nothing.
  await expect(page.getByText(text.missions.blooms.name, { exact: true })).toHaveCount(0)
  const crate = { type: 'crate', resource: 'wheat' } as const
  // The description of the board says it too, in a longer sentence.
  await expect(page.getByText(`${text.guide.hold([crate])}.`, { exact: true })).toBeAttached()
  await expect(page.getByText(text.guide.movement(4))).toBeVisible()
  // The reader has 1 step of the 3 for the second point, and Invitado 4821 has a banner.
  await expect(page.getByText(`Ana (blanco): ${text.guide.steps(1, 3)}.`)).toHaveCount(1)
  const leader = `Invitado 4821: ${text.guide.steps(4, 5)}. ${text.guide.hasBanner}.`
  await expect(page.getByText(leader)).toHaveCount(1)
})

test('cargo goes overboard only after a second press', async ({ page }) => {
  await open(page, viewOf(7))
  const crate = page.getByRole('button', {
    name: text.act.overboard(2, { type: 'crate', resource: 'wheat' }),
  })
  await expect(crate).toBeHidden()
  await page.getByRole('button', { name: text.act.throwAway }).click()
  await expect(crate).toBeVisible()
  expect(await sentMove(page)).toBeUndefined()
  await crate.click()
  await expect
    .poll(() => lastMove(page))
    .toEqual({ type: 'throw_away', ship: 1, cargo: { type: 'crate', resource: 'wheat' } })
})

test('who does not see the board reads where ships, crews and raiders are', async ({ page }) => {
  const view = viewOf(7)
  // Two players wait at the same den.
  Object.assign(view.public.board.hexes[0], { crews: [1, 0, 1, 0, 0, 0] })
  await open(page, view)
  const board = page.getByRole('region', { name: t.board.label })
  await expect(board.getByText(new RegExp(`^${t.terms.raider.title}: `))).toHaveCount(1)
  await expect(board.getByText(new RegExp(`^${t.terms.voyager.title} [12] `))).toHaveCount(5)
  const crews = [{ type: 'crew' }, { type: 'crew' }] as const
  const where = text.board.ship('blanco', 1, 'PLACE', [...crews]).split('PLACE')
  await expect(board.getByText(where[0])).toContainText(where[1])
  // Hex 0 begins the first row.
  const row = t.board.description.row(1, [text.hex.den(8, 3, 2)]).slice(0, -1)
  await expect(board.getByText(row)).toHaveCount(1)
  // "mar" alone would be any of them.
  await expect(board.getByText(where[0])).toContainText('mar, al ')
  const waiting = [
    { colour: t.status.player.colour.blue, count: 1 },
    { colour: t.status.player.colour.orange, count: 1 },
  ]
  await expect(board.getByText(text.board.crews('', waiting).slice(2))).toHaveCount(1)
})
