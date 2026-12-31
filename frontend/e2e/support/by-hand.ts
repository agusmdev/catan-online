/**
 * A whole game by hand: the bot of the engine says what a person does (adviser.py), and the person does it
 * on the page, with every button and place that the move needs. Here is what every game has. Each
 * expansion adds its own moves in its spec.
 */
import { spawn } from 'node:child_process'
import { createInterface } from 'node:readline'
import { fileURLToPath } from 'node:url'
import { t } from '../../src/i18n/es'
import type { Move } from '../../src/types/play'
import { expect, gamePage, type Page } from '../fixtures'
import { DB_URL } from './stack'

const RESOURCES = ['wood', 'brick', 'wool', 'wheat', 'ore'] as const
const indexOf = (card: string) => RESOURCES.findIndex(resource => resource === card)
export const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })

interface Advice {
  seq: number
  phase: string
  seat: number | null
  move: Move | null
  /** For a raid the seats, and for what a ship does where it is the hexes that the player could choose. */
  targets: number[]
}

/** Asks adviser.py, which runs as long as the game. */
export function adviser(game: string) {
  const script = fileURLToPath(new URL('adviser.py', import.meta.url))
  const child = spawn('uv', ['run', '--frozen', 'python', script, DB_URL, game], {
    cwd: fileURLToPath(new URL('../../../backend', import.meta.url)),
    stdio: ['pipe', 'pipe', 'inherit'],
  })
  const lines = createInterface({ input: child.stdout })[Symbol.asyncIterator]()
  const answer = async (question: object): Promise<unknown> => {
    child.stdin.write(`${JSON.stringify(question)}\n`)
    const { value, done } = await lines.next()
    if (done) throw new Error('the adviser has stopped')
    return JSON.parse(value as string)
  }
  return {
    ask: (seats: number[]) => answer(seats) as Promise<Advice>,
    /** The first move of this seat after that number, as the server stored it, or null. */
    made: (after: number, seat: number) => answer({ after, seat }) as Promise<Move | null>,
    close: () => child.kill(),
  }
}

/** The buttons near the thumb, and not those of the same name in a panel. */
export const actionBar = (page: Page) =>
  page.getByRole('group', { name: t.game.screen.actions.label })

/** Opens the panel for building, which lies on a wide table by itself while something can be bought. */
export async function openShop(page: Page) {
  const road = button(page, t.hand.buy.actionNamed('road'))
  const opens = actionBar(page).getByRole('button', {
    name: t.game.screen.actions.build,
    exact: true,
  })
  await expect(opens).toBeEnabled()
  // It can open between the look and the click, which then closes it: look again.
  await expect(async () => {
    if (!(await road.isVisible())) await opens.click({ timeout: 2000 })
    await expect(road).toBeVisible({ timeout: 1000 })
  }).toPass({ timeout: 30_000 })
}

export const at = (page: Page, key: string) => page.locator(`[data-target="${key}"]`)

/** Tries a place and confirms it. */
export async function put(page: Page, key: string, confirm: string) {
  await at(page, key).press('Enter')
  await expect(at(page, key)).toHaveAttribute('aria-pressed', 'true')
  await button(page, confirm).click()
}

/** One move of the base game by hand, without cards and without a robber. */
export async function perform(page: Page, move: Move): Promise<void> {
  const game = gamePage(page)
  const { confirmHere } = t.placing
  switch (move.type) {
    case 'roll_first':
    case 'roll_dice':
      return game.roll.click()
    case 'end_turn':
      return game.end.click()
    case 'place_settlement':
      return put(page, `corner-${move.corner}`, confirmHere.settlement)
    case 'place_road':
      return put(page, `edge-${move.edge}`, confirmHere.road)
    case 'build_road':
    case 'build_settlement': {
      const piece = move.type === 'build_road' ? 'road' : 'settlement'
      await openShop(page)
      await button(page, t.hand.buy.actionNamed(piece)).click()
      const key = move.type === 'build_road' ? `edge-${move.edge}` : `corner-${move.corner}`
      return put(page, key, confirmHere[piece])
    }
    case 'discard': {
      const add = page.locator('[data-add]')
      // It opens by itself, and this person has perhaps closed it after their own 7.
      const again = button(page, t.game.screen.actions.discard)
      await expect(add.or(again).first()).toBeVisible()
      if (!(await add.first().isVisible())) await again.click()
      await expect(add.first()).toBeVisible()
      for (const resource of RESOURCES) {
        for (let i = 0; i < move.cards[resource]; i++) await add.nth(indexOf(resource)).click()
      }
      return game.discard.click()
    }
    case 'trade_supply': {
      await button(page, t.game.screen.actions.trade).click()
      const tab = page.getByRole('tab', { name: t.trade.tabs.supply, exact: true })
      const first = page.locator('label').filter({ has: page.locator('input[name="supply-give"]') })
      // The partner of a paired turn trades only with the supply, so there is no choice of whom.
      await expect(tab.or(first).first()).toBeVisible()
      if (await tab.isVisible()) await tab.click()
      const option = (group: string) =>
        page.locator('label').filter({ has: page.locator(`input[name="${group}"]`) })
      await option('supply-give').nth(indexOf(move.give)).click()
      const rate = option('supply-rate').filter({ hasText: String(move.rate) })
      if (await rate.first().isVisible()) await rate.first().click()
      await option('supply-get').nth(indexOf(move.get)).click()
      return button(
        page,
        t.trade.supply.swapFor({ [move.give]: move.rate }, { [move.get]: 1 })
      ).click()
    }
    default:
      throw new Error(`nobody here makes a ${move.type}`)
  }
}

/** Closes what a move leaves open. */
export async function tidy(page: Page) {
  const close = page.getByRole('button', { name: t.common.close, exact: true })
  await expect(async () => {
    const open = close.filter({ visible: true })
    if ((await open.count()) > 0) await open.last().click({ timeout: 2000 })
    await expect(page.getByRole('dialog').filter({ visible: true })).toHaveCount(0, {
      timeout: 1000,
    })
  }).toPass({ timeout: 30_000 })
}
