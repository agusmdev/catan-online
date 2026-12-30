/**
 * The game with the keyboard alone, and what it says aloud. There is no pointer in this file. What is
 * said is read from the accessibility tree, as a screen reader finds it. No screen reader runs here.
 */
import { t } from '../src/i18n/es'
import {
  authHeaders,
  createRoom,
  expect,
  gamePage,
  registerUser,
  test,
  type Locator,
  type Page,
} from './fixtures'

const ANA = 'Ana (azul)'
const button = (page: Page, name: string | RegExp) =>
  page.getByRole('button', { name, exact: true }).filter({ visible: true })
const bar = (page: Page) => page.getByRole('group', { name: t.game.screen.actions.label })
const next = (page: Page) => page.getByTestId('next').dispatchEvent('click')
const sent = async (page: Page) =>
  JSON.parse((await page.getByTestId('sent').textContent()) ?? '[]') as object[]

/** Walks with Tab until the control has the focus. */
async function tabTo(page: Page, control: Locator, most = 40) {
  // Found once: to look for a role in the whole page after each key takes longer than the key.
  const element = await control.elementHandle()
  for (let step = 0; step < most; step++) {
    await page.keyboard.press('Tab')
    if (await element?.evaluate(found => found === document.activeElement)) {
      // After each change, such as when the rules arrive, the bar takes no press for half a second
      // (features/game/settle.ts), and says so.
      await expect(control).toBeEnabled()
      return
    }
  }
  throw new Error(`not reached with ${most} times Tab`)
}

/** Keeps each different thing that the two live regions say, in order. */
function listen(page: Page) {
  const heard: { urgent: boolean; text: string }[] = []
  let isOpen = true
  const last = { status: '', alert: '' }
  const done = (async () => {
    while (isOpen) {
      const tree = await page
        .getByTestId('aloud')
        .ariaSnapshot({ timeout: 1000 })
        .catch(() => '')
      for (const role of ['status', 'alert'] as const) {
        const text = new RegExp(`- ${role}:\\s+- paragraph: (.*)`).exec(tree)?.[1] ?? ''
        if (text && text !== last[role]) heard.push({ urgent: role === 'alert', text })
        last[role] = text || last[role]
      }
      await new Promise(resolve => setTimeout(resolve, 120))
    }
  })()
  return {
    heard,
    /** Waits until something with these words was said, and tells how. */
    async hears(words: string | RegExp) {
      const find = () =>
        heard.find(({ text }) =>
          typeof words === 'string' ? text.includes(words) : words.test(text)
        )
      await expect
        .poll(() => find()?.text ?? heard.map(({ text }) => text), {
          timeout: 15_000,
        })
        .toEqual(
          typeof words === 'string' ? expect.stringContaining(words) : expect.stringMatching(words)
        )
      return find()
    },
    stop: async () => {
      isOpen = false
      await done
    },
  }
}

async function open(page: Page, caso: string) {
  await page.goto(`/dev/tratos?caso=${caso}`)
  await expect(page.getByLabel(t.board.label, { exact: true })).toBeVisible()
}

test('the setup and a whole turn against bots, with the keyboard alone', async ({
  api,
  loginAs,
}) => {
  test.setTimeout(90_000)
  const user = await registerUser(api)
  const { room_id } = await createRoom(api, user, {
    board: 'variable',
    players: 3,
    turn_seconds: null,
    bots: 'easy',
  })
  const headers = authHeaders(user)
  for (const seat of [1, 2])
    await api.put(`/rooms/${room_id}/seats/${seat}/bot`, { headers, data: {} })
  const started = await api.post(`/rooms/${room_id}/start`, { headers })
  const { game_id } = (await started.json()) as { game_id: string }
  const page = await loginAs(user)
  await page.goto(`/partida/${game_id}`)
  const game = gamePage(page)
  await expect(game.board).toBeVisible()
  const voice = listen(page)

  // Nothing behind the game takes the focus first: it goes round the table, from the board to the
  // way out, before anything that asks for a move.
  await page.keyboard.press('Tab')
  await expect(page.locator('[data-table="board"] button:focus')).toBeVisible()
  await tabTo(page, page.getByRole('link', { name: t.game.screen.leaveKeepingSeat }), 5)

  const focusedPlace = page.locator('[data-target]:focus')
  /** Until `goal` has the focus, does what the game puts the focus on. Never Tab. */
  const playUntil = async (goal: Locator) => {
    await expect(async () => {
      if (await goal.evaluateAll(found => found.includes(document.activeElement as never))) return
      if (await focusedPlace.isVisible()) {
        await page.keyboard.press('ArrowDown')
        await page.keyboard.press('Enter')
        await expect(focusedPlace).toHaveAttribute('aria-pressed', 'true', { timeout: 500 })
        await page.keyboard.press('Enter')
      } else if (await page.locator('[data-focus-home] button:focus').isVisible()) {
        await page.keyboard.press('Enter')
      }
      throw new Error('not yet')
    }).toPass({ intervals: [300], timeout: 60_000 })
  }

  /** The bar takes no press just after it changes (ActionBar), so a person presses again. */
  const press = async (control: Locator) => {
    const ready = control.and(page.locator(':enabled'))
    await expect(async () => {
      if (await ready.and(page.locator(':focus')).isVisible()) await page.keyboard.press('Enter')
      await expect(ready).toBeHidden({ timeout: 1000 })
    }).toPass({ intervals: [100], timeout: 20_000 })
  }

  // The first roll is far from the first Tab. After it the focus follows the game.
  if (await game.roll.isVisible()) {
    await tabTo(page, game.roll)
    await page.keyboard.press('Enter')
  }
  // Who ties for the highest rolls again.
  await playUntil(focusedPlace)
  await voice.hears(`${t.aloud.yourTurn} ${t.status.turn.mine.setup_settlement(1)}`)
  // One stop for the Tab key among all the corners.
  await expect(page.locator('[data-target][tabindex="0"]')).toHaveCount(1)

  const turn = page.getByText(/^Turno \d+$/)
  await playUntil(game.roll.and(page.locator(':enabled')))
  await expect(turn).toBeVisible()
  // The board says where the roads of the three are, with the length that the engine counts.
  // A bot that plays before me may have built one or two more by now.
  await expect(game.board.getByText(/^[2-4] carreteras .+ Ruta más larga: [1-4]\.$/)).toHaveCount(3)
  await voice.hears(`${t.aloud.yourTurn} ${t.status.turn.mine.roll}`)

  await press(game.roll)
  await voice.hears(/Sacaste \d+ \(\d y \d\)\./)
  await playUntil(game.end.and(page.locator(':enabled')))
  const before = await turn.innerText()
  await press(game.end)
  await expect(turn).not.toHaveText(before)
  await expect(page.locator('body')).not.toBeFocused()
  await voice.stop()
  // Two bots play fast, and what is said stays short.
  for (const { text } of voice.heard) expect(text.length).toBeLessThan(420)
})

test('an offer is read out, accepted by keyboard, and the focus stays in the game', async ({
  page,
}) => {
  await open(page, 'asked')
  const voice = listen(page)
  await next(page)
  const offer = await voice.hears(t.aloud.offer(ANA, { ore: 1 }, { wood: 1 }))
  expect(offer?.urgent).toBe(false)
  await tabTo(page, button(page, t.trade.offer.accept))
  await page.keyboard.press('Enter')
  expect(await sent(page)).toMatchObject([{ type: 'accept_trade', get: { wood: 1 } }])
  // The offer changes, and then its author goes on: the answer buttons are gone.
  await next(page)
  await voice.hears(t.aloud.offer(ANA, { wool: 1, wheat: 2, ore: 3 }, { wood: 2, brick: 1 }))
  await button(page, t.trade.offer.accept).focus()
  await next(page)
  await voice.hears(t.trade.ended.movedOn(ANA))
  await expect(bar(page)).toBeFocused()
  await voice.stop()
})

test('the answers to my offer are said, and closing the sheet gives the focus back', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await open(page, 'mine')
  const voice = listen(page)
  const trade = button(page, t.game.screen.actions.trade)
  await tabTo(page, trade)
  await page.keyboard.press('Enter')
  await expect(page.getByRole('dialog')).toBeVisible()
  // The page is hidden behind the sheet, and still speaks.
  await next(page)
  await voice.hears(t.aloud.accepted('Bruno'))
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toBeHidden()
  await expect(trade).toBeFocused()
  await voice.stop()
})

test('that my turn begins is urgent', async ({ page }) => {
  await open(page, 'my_turn')
  const voice = listen(page)
  await next(page)
  const asked = await voice.hears(`${t.aloud.yourTurn} ${t.status.turn.mine.roll}`)
  expect(asked?.urgent).toBe(true)
  await voice.stop()
})

test('a seven: I discard by keyboard', async ({ page }) => {
  await open(page, 'discard')
  const voice = listen(page)
  await voice.hears('Descarta')
  await voice.stop()
  const card = (name: string) => button(page, new RegExp(`^Agregar ${name}`))
  await tabTo(page, card('madera'))
  await page.keyboard.press('ArrowUp')
  await page.keyboard.press('ArrowUp')
  await page.keyboard.press('ArrowLeft')
  await expect(card('mineral')).toBeFocused()
  for (let count = 0; count < 3; count++) await page.keyboard.press('ArrowUp')
  await tabTo(page, button(page, t.robber.discard.confirm(5)))
  await page.keyboard.press('Enter')
  expect(await sent(page)).toMatchObject([{ type: 'discard', cards: { wood: 2, ore: 3 } }])
  await next(page)
  await expect(bar(page)).toBeFocused()
})

test('a theft from me is urgent, and others never hear which card it was', async ({ page }) => {
  await open(page, 'robbing')
  const victim = listen(page)
  for (let update = 0; update < 3; update++) await next(page)
  const theft = await victim.hears(`${ANA} te robó 1 de cereales.`)
  expect(theft?.urgent).toBe(true)
  await victim.stop()
  // Others hear that a card was taken, never which one.
  await open(page, 'steal_seen')
  const other = listen(page)
  await next(page)
  await other.hears(`${ANA} le robó una carta a Bruno.`)
  await other.stop()
  expect(other.heard.map(({ text }) => text).join()).not.toMatch(/te robó|robó 1 de/)
})
