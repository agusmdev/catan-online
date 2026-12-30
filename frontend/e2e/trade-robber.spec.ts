/**
 * Trades, discards, robber and theft on the real game screen of /dev/tratos: one update at a time,
 * with the real rules engine saying what is legal. `sent` is what would go to the server.
 */
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import {
  authHeaders,
  createGuest,
  test,
  expect,
  type Locator,
  type Page,
  type TestUser,
} from './fixtures'
import { DB_URL } from './support/stack'

const NONE = { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0 }
const { offer, answers, form, supply, ended } = t.trade
const ANA = 'Ana (azul)'

async function open(page: Page, caso: string) {
  await page.goto(`/dev/tratos?caso=${caso}`)
  // Under an open sheet the board is hidden from roles.
  await expect(page.getByLabel(t.board.label, { exact: true })).toBeVisible()
}
/** The next update arrives. No pointer and no focus: those are the player's. */
const next = (page: Page) => page.getByTestId('next').dispatchEvent('click')
const sent = async (page: Page) =>
  JSON.parse((await page.getByTestId('sent').textContent()) ?? '[]') as object[]
const button = (page: Page, name: string | RegExp) =>
  page.getByRole('button', { name, exact: true }).filter({ visible: true })
const says = (page: Page, text: string) =>
  expect(page.getByText(text).filter({ visible: true }).first()).toBeVisible()
const side = (page: Page, name: string) => page.getByRole('group', { name, exact: true })
const add = (page: Page, name: string, resource: 'wood' | 'brick' | 'wool' | 'wheat' | 'ore') =>
  side(page, name).getByRole('button', {
    name: new RegExp(`^Agregar ${t.game.resource[resource]}`, 'i'),
  })

/**
 * The next update brings other terms, and a tap that was on its way comes `at` that moment: as soon
 * as the new button is there, or as soon as a device that needed a second to draw it has done so.
 * It happens inside the page, because from here the tap could come so late that it would be meant.
 * Gives the time from the new terms to the tap, in ms.
 */
const tapNewTerms = (page: Page, terms: string, at: 'once there' | 'once drawn slowly') =>
  page.evaluate(
    async ([label, terms, at]) => {
      const task = () => new Promise(resolve => setTimeout(resolve))
      const frame = () => new Promise<number>(resolve => requestAnimationFrame(resolve))
      const accept = () =>
        document.querySelector(`[role=img][aria-label="${terms}"]`) &&
        [...document.querySelectorAll('button')].find(
          button => button.textContent === label && !button.disabled && button.checkVisibility()
        )
      const shown = new Promise<void>(resolve => {
        const watch = new MutationObserver(() => {
          if (!accept()) return
          watch.disconnect()
          resolve()
        })
        watch.observe(document.body, { subtree: true, childList: true, attributes: true })
      })
      document.querySelector<HTMLElement>('[data-testid=next]')?.click()
      await shown
      let since = performance.now()
      if (at === 'once drawn slowly') {
        // The page has the new button and could not draw it yet.
        await task()
        const end = performance.now() + 1000
        while (performance.now() < end);
        await frame()
        await frame()
        since = performance.now()
        // Too soon for anybody who saw them, and time enough for a guard that began too early to end.
        await new Promise(resolve => setTimeout(resolve, 100))
      }
      const button = accept()
      if (!button) throw new Error('the new terms are gone')
      const late = performance.now() - since
      button.click()
      return late
    },
    [offer.accept, terms, at] as const
  )

/** "Das" and "Recibes" of the trades on screen, in reading order. */
const sides = (page: Page) =>
  page
    .getByRole('paragraph')
    .filter({ hasText: new RegExp(`^(${t.trade.give}|${t.trade.receive})$`), visible: true })

test('a trade from somebody else and my answer say first what I receive, my offer what I give', async ({
  page,
}) => {
  const { give, receive } = t.trade
  await open(page, 'asked')
  await next(page)
  await expect(sides(page)).toHaveText([receive, give])
  // The same offer in the sheet, once I accepted it.
  await open(page, 'accepted')
  await button(page, offer.see).click()
  await expect(
    page.getByRole('article', { name: offer.seen(ANA) }).filter({ visible: true })
  ).toBeVisible()
  await expect(sides(page)).toHaveText([receive, give])
  // My answer: every suggestion says which side is which, and the form has the same order.
  await open(page, 'asked')
  await next(page)
  await button(page, offer.otherLabel).click()
  const quick = button(page, form.quickNamed({ wood: 1 }, { ore: 2 }))
  await expect(quick).toHaveText(new RegExp(`^${receive}.*${give}`))
  const groups = page.getByRole('group', { name: new RegExp(`^(${give}|${receive})$`) })
  await expect(groups).toHaveText([new RegExp(`^${receive}`), new RegExp(`^${give}`)])
  // What I proposed, once it is sent.
  await open(page, 'proposed')
  await button(page, offer.see).click()
  await expect(sides(page)).toHaveText([receive, give])
  // My offer, and under it what an opponent proposes to me.
  await open(page, 'mine')
  await next(page)
  await next(page)
  await button(page, offer.see).click()
  await expect(sides(page)).toHaveText([give, receive, receive, give])
})

test.describe('an offer to me', () => {
  test('is accepted or declined in one tap, with its own terms and turn', async ({ page }) => {
    await open(page, 'asked')
    await next(page)
    await button(page, offer.accept).click()
    const terms = { turn: 9, give: { ...NONE, ore: 1 }, get: { ...NONE, wood: 1 } }
    expect(await sent(page)).toEqual([{ type: 'accept_trade', ...terms }])
    await open(page, 'asked')
    await next(page)
    await button(page, offer.decline).click()
    expect(await sent(page)).toEqual([{ type: 'decline_trade', ...terms }])
  })

  test('that changes under my finger is not accepted', async ({ page }) => {
    await open(page, 'asked')
    await next(page)
    const accept = button(page, offer.accept)
    await expect(accept).toBeEnabled()
    await accept.hover()
    await page.mouse.down()
    await next(page)
    await expect(page.getByRole('img', { name: '3 de mineral' }).first()).toBeAttached()
    await page.mouse.up()
    expect(await sent(page)).toEqual([])
    // After that the new terms can be accepted, and only those.
    await accept.click()
    expect(await sent(page)).toMatchObject([{ get: { ...NONE, wood: 2, brick: 1 } }])
  })

  for (const at of ['once there', 'once drawn slowly'] as const) {
    test(`that changes before my tap lands is not accepted: ${at}`, async ({ page }) => {
      await expect(async () => {
        await open(page, 'asked')
        await next(page)
        await expect(button(page, offer.accept)).toBeEnabled()
        const late = await tapNewTerms(page, '3 de mineral', at)
        // Only if this machine stopped the page just then: the tap was as good as meant.
        expect(late).toBeLessThan(400)
      }).toPass()
      expect(await sent(page)).toEqual([])
      await button(page, offer.accept).click()
      expect(await sent(page)).toMatchObject([{ get: { ...NONE, wood: 2, brick: 1 } }])
    })
  }

  test('closes calmly when the active player goes on', async ({ page }) => {
    await open(page, 'asked')
    await next(page)
    await next(page)
    await next(page)
    await says(page, ended.movedOn(ANA))
    await expect(button(page, offer.accept)).toHaveCount(0)
  })

  test('that I cannot pay says why, and I can still propose', async ({ page }) => {
    await open(page, 'poor')
    await says(page, offer.missing({ wood: 1 }))
    await expect(button(page, offer.accept)).toHaveCount(0)
    await expect(button(page, offer.decline)).toBeEnabled()
    await expect(button(page, offer.otherLabel)).toBeEnabled()
  })

  test('is answered with something else in two taps', async ({ page }) => {
    await open(page, 'asked')
    await next(page)
    await button(page, offer.otherLabel).click()
    await button(page, form.quickNamed({ wood: 1 }, { ore: 2 })).click()
    expect(await sent(page)).toEqual([
      { type: 'propose_trade', turn: 9, give: { ...NONE, wood: 1 }, get: { ...NONE, ore: 2 } },
    ])
    await expect(page.getByRole('dialog')).toBeHidden()
  })

  test('with one side open takes a proposal and no answer', async ({ page }) => {
    await open(page, 'looking')
    await says(page, t.status.turn.theirs.request(ANA))
    await expect(button(page, offer.accept)).toHaveCount(0)
    await button(page, offer.propose).click()
    await button(page, form.quickNamed({ wood: 2 }, { ore: 1 })).click()
    expect(await sent(page)).toMatchObject([{ type: 'propose_trade', give: { wood: 2 } }])
    await next(page)
    await says(page, ended.withdrawn(ANA))
  })
})

test('I propose when nobody asked, by keyboard, only what I hold', async ({ page }) => {
  await open(page, 'asked')
  await expect(button(page, t.game.screen.actions.trade)).toBeEnabled()
  await button(page, t.game.screen.actions.trade).press('Enter')
  const send = button(page, form.propose)
  await add(page, t.trade.give, 'wood').press('ArrowRight')
  await page.keyboard.press('ArrowUp')
  await page.keyboard.press('ArrowUp')
  await says(page, form.noMore('brick'))
  await expect(send).toBeDisabled()
  await add(page, t.trade.receive, 'brick').press('Enter')
  await says(page, form.bothSides('brick'))
  await add(page, t.trade.receive, 'ore').press('Enter')
  await send.press('Enter')
  expect(await sent(page)).toEqual([
    { type: 'propose_trade', turn: 9, give: { ...NONE, brick: 1 }, get: { ...NONE, ore: 1 } },
  ])
})

test('I withdraw my proposal', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await open(page, 'proposed')
  await button(page, offer.see).click()
  await button(page, t.trade.proposal.withdraw).click()
  expect(await sent(page)).toEqual([{ type: 'withdraw_proposal' }])
})

test.describe('my offer', () => {
  test('may bluff, and only I am told', async ({ page }) => {
    await open(page, 'nothing')
    await button(page, t.game.screen.actions.trade).click()
    for (let index = 0; index < 5; index++) await add(page, t.trade.give, 'ore').click()
    await says(page, form.bluff({ ore: 1 }))
    await button(page, form.offer).click()
    expect(await sent(page)).toEqual([
      { type: 'offer_trade', give: { ...NONE, ore: 5 }, get: NONE },
    ])
  })

  test('is closed with who accepted, in one tap on a phone', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 })
    await open(page, 'mine')
    await says(page, answers.wait)
    await next(page)
    await says(page, answers.ready(['Bruno']))
    await button(page, answers.closeWith('Bruno')).click()
    expect(await sent(page)).toEqual([
      { type: 'confirm_trade', seat: 1, give: { ...NONE, ore: 1 }, get: { ...NONE, wood: 1 } },
    ])
  })

  test('shows every answer, and why one cannot be closed', async ({ page }) => {
    await open(page, 'mine')
    await next(page)
    await next(page)
    await button(page, offer.see).click()
    const list = page.getByRole('list', { name: answers.label }).filter({ visible: true })
    await expect(list.getByRole('listitem')).toHaveText([
      new RegExp(answers.accepted),
      new RegExp(answers.proposes),
      new RegExp(answers.declined),
    ])
    await button(page, answers.closeWith('Invitado 4821')).click()
    expect(await sent(page)).toMatchObject([{ seat: 2, give: { ore: 2 }, get: { wheat: 1 } }])
    // Bruno changed his mind: his button now belongs to other terms, which I cannot pay.
    await next(page)
    await says(page, answers.cannot({ brick: 2 }))
    await expect(button(page, answers.closeWith('Bruno'))).toHaveCount(0)
  })

  test('is replaced or withdrawn', async ({ page }) => {
    await open(page, 'mine')
    await button(page, offer.see).click()
    await button(page, offer.withdraw).click()
    await button(page, offer.edit).click()
    await expect(button(page, form.replace)).toBeDisabled()
    await add(page, t.trade.receive, 'wool').click()
    await button(page, form.replace).click()
    expect(await sent(page)).toEqual([
      { type: 'cancel_offer' },
      { type: 'offer_trade', give: { ...NONE, ore: 1 }, get: { ...NONE, wood: 1, wool: 1 } },
    ])
  })
})

test('beside a proposal, "Comerciar" makes something new, and only who proposes is shown', async ({
  page,
}) => {
  await open(page, 'counter')
  await next(page)
  const strip = page.getByText(answers.proposal(['Bruno'])).locator('..')
  await expect(strip).toBeVisible()
  await expect(strip.locator('.lucide-ellipsis')).toHaveCount(0)
  await expect(strip.locator('.lucide-message-circle')).toHaveCount(1)
  await button(page, offer.see).click()
  await expect(button(page, answers.closeWith('Bruno'))).toBeVisible()
  await button(page, t.game.screen.actions.trade).click()
  await expect(button(page, form.offer)).toBeVisible()
  await expect(page.getByRole('tab', { name: t.trade.tabs.supply })).toBeVisible()
  await button(page, t.game.screen.actions.trade).click()
  await expect(button(page, form.offer)).toHaveCount(0)
})

test('an offer half made stays when a tablet is turned', async ({ page }) => {
  await page.setViewportSize({ width: 1024, height: 1366 })
  await open(page, 'nothing')
  await button(page, t.game.screen.actions.trade).click()
  await add(page, t.trade.give, 'wood').click()
  await add(page, t.trade.receive, 'wool').click()
  const chosen = (name: string) =>
    side(page, name).getByRole('button', { name: /^Agregar \S+ 1 de/ })
  for (const width of [1366, 1024]) {
    await page.setViewportSize({ width, height: width === 1366 ? 1024 : 1366 })
    await expect(page.getByRole('dialog')).toHaveCount(width === 1366 ? 0 : 1)
    await expect(chosen(t.trade.give)).toHaveCount(1)
    await expect(chosen(t.trade.receive)).toHaveCount(1)
  }
  // Closed by the player, it is gone.
  await page.keyboard.press('Escape')
  await button(page, t.game.screen.actions.trade).click()
  await expect(chosen(t.trade.give)).toHaveCount(0)
})

test('a spectator sees the terms and the answers, and no button to trade', async ({ page }) => {
  for (const width of [360, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, 'watching')
    await button(page, offer.see).click()
    const sheet = page.getByRole('dialog', { name: t.trade.title })
    await expect(sheet).toContainText(`${t.trade.gives(ANA)}`)
    await expect(sheet.getByRole('list', { name: answers.label })).toContainText(answers.accepted)
    await expect(sheet.getByRole('button')).toHaveCount(1)
  }
})

test('a closed trade says what each side got', async ({ page }) => {
  await open(page, 'accepted')
  await next(page)
  await says(page, ended.doneMine(ANA, { wood: 1 }, { ore: 1 }))
})

test('the supply: the best rate first, and 4:1 always open', async ({ page }) => {
  const pick = (name: string | RegExp) =>
    page.getByRole('radio', { name, exact: true }).press('Space')
  await open(page, 'ports')
  await button(page, t.game.screen.actions.trade).click()
  await page.getByRole('tab', { name: t.trade.tabs.supply }).click()
  await pick(/^Mineral: tienes/)
  await expect(page.getByRole('radio', { name: /^3 por 1/ })).toBeChecked()
  await pick('Arcilla')
  await button(page, supply.swapFor({ ore: 3 }, { brick: 1 })).click()
  await pick(/^4 por 1/)
  await button(page, supply.swapFor({ ore: 4 }, { brick: 1 })).click()
  await pick(/^Cereales: tienes/)
  await expect(page.getByRole('radio', { name: /^2 por 1.*puerto de cereales/ })).toBeChecked()
  await expect(page.getByRole('radio', { name: /^3 por 1.*No te alcanza/ })).toBeDisabled()
  expect(await sent(page)).toEqual([
    { type: 'trade_supply', give: 'ore', rate: 3, get: 'brick' },
    { type: 'trade_supply', give: 'ore', rate: 4, get: 'brick' },
  ])
})

for (const [width, height] of [
  [360, 740],
  [1280, 800],
]) {
  test(`the supply at ${width}x${height}: both questions can be answered without scrolling`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height })
    await open(page, 'ports')
    await button(page, t.game.screen.actions.trade).click()
    await page.getByRole('tab', { name: t.trade.tabs.supply }).click()
    // A finger, so what lies under the button at the bottom is out of reach.
    const tap = async (name: string | RegExp) => {
      const tile = page
        .locator('label')
        .filter({ has: page.getByRole('radio', { name, exact: true }) })
      const center = () =>
        tile.evaluate(label => {
          const { x, y, width, height } = label.getBoundingClientRect()
          const point = { x: x + width / 2, y: y + height / 2 }
          return { ...point, isFree: label.contains(document.elementFromPoint(point.x, point.y)) }
        })
      await expect.poll(async () => (await center()).isFree).toBe(true)
      const { x, y } = await center()
      await page.mouse.click(x, y)
    }
    await tap(/^Mineral: tienes/)
    await tap('Arcilla')
    await button(page, supply.swapFor({ ore: 3 }, { brick: 1 })).click()
    expect(await sent(page)).toMatchObject([{ type: 'trade_supply', rate: 3 }])
  })
}

test('a phone says which card I bought and that my time ran out, also in a sheet', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await open(page, 'own_news')
  const { build } = t.game.screen.actions
  await button(page, build).click()
  await next(page)
  const sheet = page.getByRole('dialog')
  const bought = t.status.event.development_bought_seen({ name: '', me: true }, 'monopoly')
  await expect(sheet.getByText(bought)).toBeInViewport()
  await page.keyboard.press('Escape')
  await says(page, bought)

  // The sheet of a trade closes with the turn: the line says why.
  await button(page, t.game.screen.actions.trade).click()
  await next(page)
  await expect(sheet).toHaveCount(0)
  await says(page, t.status.ownNews.turnOver)
})

test('a 2:1 port helps only with its own resource, and the hint says so', async ({ page }) => {
  await open(page, 'ore_port')
  await button(page, t.game.screen.actions.trade).click()
  await page.getByRole('tab', { name: t.trade.tabs.supply }).click()
  await says(page, 'Todavía no te alcanza: necesitas 2 de mineral o 4 cartas iguales.')
})

test.describe('a seven', () => {
  test('I discard exactly what I owe, then wait for the rest', async ({ page }) => {
    await open(page, 'discard')
    const confirm = page.getByRole('button', { name: t.robber.discard.confirm(5) })
    const card = (name: string) =>
      page.getByRole('button', { name: new RegExp(`^Agregar ${name}`) })
    for (const name of ['madera', 'madera', 'mineral', 'mineral']) await card(name).click()
    await expect(confirm).toBeDisabled()
    await card('mineral').click()
    await says(page, t.robber.discard.summary({ wood: 2, ore: 3 }))
    await confirm.click()
    expect(await sent(page)).toEqual([{ type: 'discard', cards: { ...NONE, wood: 2, ore: 3 } }])
    await next(page)
    await expect(confirm).toBeHidden()
    await says(page, t.status.turn.theirs.discard(['Bruno']))
  })

  test('the sheet can be closed to see the board, and opened again', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 })
    await open(page, 'discard')
    const sheet = page.getByRole('dialog')
    await sheet.getByRole('button', { name: t.common.close }).click()
    await expect(sheet).toBeHidden()
    await button(page, t.game.screen.actions.discard).click()
    await sheet.getByRole('button', { name: t.robber.discard.suggest }).click()
    await expect(sheet.getByRole('button', { name: t.robber.discard.confirm(5) })).toBeEnabled()
  })

  test('everybody else sees who still chooses, with a clock', async ({ page }) => {
    await open(page, 'waiting')
    await says(page, t.status.turn.theirs.discard([ANA, 'Bruno']))
    await expect(
      page
        .getByRole('timer', { name: /^Tiempo de Bruno: / })
        .filter({ visible: true })
        .first()
    ).toBeVisible()
    await next(page)
    await says(page, t.status.turn.theirs.discard([ANA]))
  })
})

test.describe('the robber', () => {
  test('says why it moves and who could be robbed before I confirm', async ({ page }) => {
    await open(page, 'seven')
    await says(page, t.robber.move.ask('seven'))
    await open(page, 'knight')
    await says(page, t.robber.move.ask('knight'))
    const places = page.getByRole('group', { name: /^Lugares/ }).getByRole('button')
    await places.nth(8).press('Enter')
    await says(page, t.robber.move.willSteal)
    expect(await sent(page)).toEqual([])
    await button(page, t.placing.confirmHere.robber).click()
    expect(await sent(page)).toMatchObject([{ type: 'move_robber' }])
  })

  test('does not promise a card of a rival who has none', async ({ page }) => {
    await open(page, 'knight_poor')
    const places = page.getByRole('group', { name: /^Lugares/ }).getByRole('button')
    await places.nth(8).press('Enter')
    await says(page, t.robber.move.nothing)
    await expect(page.getByText(t.robber.move.willSteal, { exact: true })).toHaveCount(0)
  })

  test('steals from who I choose, and shows me the card', async ({ page }) => {
    await open(page, 'steal')
    await button(page, t.robber.steal.from('Bruno', 4)).click()
    expect(await sent(page)).toEqual([{ type: 'steal', seat: 1 }])
    await next(page)
    await says(page, 'Le robaste 1 de mineral a Bruno.')
  })

  test('the victim sees the card, the rest only that one was taken', async ({ page }) => {
    await open(page, 'robbing')
    await says(page, t.robber.wait.moves(ANA, 'knight'))
    await next(page)
    await says(page, t.robber.wait.bot(ANA))
    await next(page)
    await next(page)
    await says(page, `${ANA} te robó 1 de cereales.`)
    await open(page, 'steal_seen')
    await next(page)
    await says(page, `${ANA} le robó una carta a Bruno.`)
  })
})

for (const [width, height] of [
  [360, 740],
  [768, 1024],
  [1440, 900],
  [844, 390],
]) {
  test.describe(`${width}x${height}`, () => {
    test.use({ viewport: { width, height }, hasTouch: true })
    test(`by touch, nothing moves the board or is cut at ${width}x${height}`, async ({ page }) => {
      await open(page, 'asked')
      const board = page.getByRole('region', { name: t.board.label })
      const before = await board.boundingBox()
      await next(page)
      await next(page)
      const accept = button(page, offer.accept)
      await expect(accept).toBeInViewport({ ratio: 1 })
      expect((await board.boundingBox())?.height).toBe(before?.height)
      // Every card of the offer can be read before accepting it.
      for (const name of [
        '2 de madera',
        '1 de arcilla',
        '1 de lana',
        '2 de cereales',
        '3 de mineral',
      ])
        await expect(
          page.getByRole('img', { name, exact: true }).filter({ visible: true }).first()
        ).toBeInViewport({ ratio: 1 })
      await accept.tap()
      expect(await sent(page)).toMatchObject([{ type: 'accept_trade' }])
    })
  })
}

test.describe('a double tap', () => {
  test.use({ hasTouch: true })

  /** Where the finger is: to the right in the button, over what may come next. */
  async function spotOn(target: Locator) {
    await expect(target).toBeEnabled()
    const box = await target.boundingBox()
    if (!box) throw new Error('not on screen')
    return [box.x + box.width * 0.75, box.y + box.height / 2] as const
  }

  /**
   * Taps, lets the answer of the server in, and taps the same place again as soon as the bar shows
   * `after` with nothing over it. All but the first tap happens inside the page, which waits for it
   * already: on a busy machine a second tap from here could come so late that it would count as meant.
   */
  async function tapTwice(page: Page, target: Locator, after: string) {
    const [x, y] = await spotOn(target)
    // It listens before the first tap: one that came sooner would never be answered.
    const listening = await page.evaluateHandle(
      ([x, y, after, label]) => ({
        second: new Promise<void>(resolve => {
          const tap = () => {
            const bar = document.querySelector(`[role=group][aria-label="${label}"]`)
            const isCovered = document.querySelector('[role=dialog]')
            if (isCovered || !bar?.textContent?.includes(after)) return requestAnimationFrame(tap)
            document
              .elementFromPoint(x, y)
              ?.dispatchEvent(
                new MouseEvent('click', { bubbles: true, cancelable: true, detail: 1 })
              )
            resolve()
          }
          const answer = () => {
            document.querySelector<HTMLElement>('[data-testid=next]')?.click()
            tap()
          }
          window.addEventListener('click', answer, { once: true })
        }),
      }),
      [x, y, after, t.game.screen.actions.label] as const
    )
    await page.touchscreen.tap(x, y)
    await listening.evaluate(({ second }) => second)
  }

  // The bar is the same one in all the layouts: the narrowest and the widest.
  test('on the dice does not end the turn', async ({ page }) => {
    for (const [width, height] of [
      [360, 740],
      [1440, 900],
    ]) {
      await page.setViewportSize({ width, height })
      await open(page, 'roll')
      await tapTwice(page, button(page, t.status.turn.roll), t.status.turn.end)
      // The keyboard works, and the end of the turn is there for who means it.
      await expect(button(page, t.status.turn.end)).toBeEnabled()
      expect(await sent(page)).toEqual([{ type: 'roll_dice' }])
      await button(page, t.status.turn.end).press('Enter')
      expect(await sent(page)).toEqual([{ type: 'roll_dice' }, { type: 'end_turn' }])
    }
  })

  test('on a victim or on "Aceptar" does nothing more', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 })
    await open(page, 'steal')
    await tapTwice(page, button(page, /^Robar a/).last(), t.status.turn.end)
    await expect(button(page, t.status.turn.end)).toBeEnabled()
    expect(await sent(page)).toMatchObject([{ type: 'steal' }])

    await open(page, 'accepted_now')
    await tapTwice(page, button(page, offer.accept), t.game.screen.actions.trade)
    await expect(button(page, t.game.screen.actions.trade)).toBeEnabled()
    expect(await sent(page)).toMatchObject([{ type: 'accept_trade' }])
    await expect(page.getByRole('dialog')).toHaveCount(0)
  })

  test('on "Ofrecer" does not end the turn that was under the sheet', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 })
    await open(page, 'nothing')
    await button(page, t.game.screen.actions.trade).tap()
    await add(page, t.trade.give, 'ore').tap()
    await tapTwice(page, button(page, form.offer), t.status.turn.end)
    await expect(button(page, t.status.turn.end)).toBeEnabled()
    expect(await sent(page)).toMatchObject([{ type: 'offer_trade' }])
  })

  test('a finger or a key that stays down does not press what comes next', async ({ page }) => {
    await open(page, 'roll')
    const spot = await spotOn(button(page, t.status.turn.roll))
    await page.mouse.move(...spot)
    await page.mouse.down()
    await next(page)
    await expect(button(page, t.status.turn.end)).toBeEnabled()
    await page.mouse.up()
    expect(await sent(page)).toEqual([])

    await open(page, 'roll')
    await expect(button(page, t.status.turn.roll)).toBeEnabled()
    await button(page, t.status.turn.roll).focus()
    await page.keyboard.down('Enter')
    await next(page)
    await expect(button(page, t.status.turn.end)).toBeEnabled()
    // A key that is held repeats: only the first press counts.
    await page.keyboard.down('Enter')
    await page.keyboard.up('Enter')
    expect(await sent(page)).toEqual([{ type: 'roll_dice' }])
    await page.keyboard.press('Enter')
    expect(await sent(page)).toEqual([{ type: 'roll_dice' }, { type: 'end_turn' }])
  })
})

test.describe('on the real server', () => {
  // Up to three browsers that wait for each other.
  test.slow()

  // A room starts at the first placement, and the dice are secret: these positions are far from it,
  // so the backend's own helpers store the game. Whole games from a room are in live-game.spec.ts.
  const DEAL = `
import json, sys
from tests.e2e.stack import Database
from tests.e2e.table import start_game
from tests.e2e.test_play import position
url, phase, hands, *users = sys.argv[1:]
state = position("main", **json.loads(hands))
if phase == "discard":
    turn = state["phase"]["turn"]
    state["phase"] = {"type": "discard", "turn": turn, "dice": [3, 4], "pending": [0, 1]}
print(start_game(Database(url), users, state=state))
`
  /** A game in this phase, with seat 0 active, and a page for each of the first seats. */
  async function deal(
    {
      api,
      loginAs,
    }: { api: Parameters<typeof createGuest>[0]; loginAs: (user: TestUser) => Promise<Page> },
    phase: 'main' | 'discard',
    hands: Record<string, object> = {},
    seats = 2
  ) {
    const users = await Promise.all(
      ['Alma', 'Bruno', 'Celia', 'Dario'].map(name => createGuest(api, name))
    )
    const ids = await Promise.all(
      users.map(async user => {
        const response = await api.get('/users/me', { headers: authHeaders(user) })
        return ((await response.json()) as { id: string }).id
      })
    )
    const gameId = execFileSync(
      'uv',
      ['run', 'python', '-c', DEAL, DB_URL, phase, JSON.stringify(hands), ...ids],
      { cwd: fileURLToPath(new URL('../../backend', import.meta.url)), encoding: 'utf8' }
    ).trim()
    const pages = await Promise.all(users.slice(0, seats).map(loginAs))
    await Promise.all(pages.map(page => page.goto(`/partida/${gameId}`)))
    for (const page of pages)
      await expect(page.getByLabel(t.board.label, { exact: true })).toBeVisible()
    return pages
  }

  test('an offer is accepted and closed, and the next one is closed by a turn', async ({
    api,
    loginAs,
  }) => {
    const [alma, bruno] = await deal({ api, loginAs }, 'main')
    const make = async () => {
      await button(alma, t.game.screen.actions.trade).click()
      await add(alma, t.trade.give, 'wood').click()
      await add(alma, t.trade.receive, 'ore').click()
      await button(alma, form.offer).click()
    }
    await make()
    await says(bruno, t.status.turn.theirs.offer('Alma'))
    await button(bruno, offer.accept).click()
    await says(bruno, offer.accepted('Alma'))
    await button(alma, answers.closeWith('Bruno')).first().click()
    await says(alma, ended.doneMine('Bruno', { wood: 1 }, { ore: 1 }))
    await says(bruno, ended.doneMine('Alma', { ore: 1 }, { wood: 1 }))

    await make()
    await button(bruno, offer.otherLabel).click()
    await button(bruno, form.quickNamed({ wool: 1 }, { wood: 1 })).click()
    await button(alma, answers.closeWith('Bruno')).first().click()
    await says(bruno, ended.doneMine('Alma', { wool: 1 }, { wood: 1 }))

    await make()
    await says(bruno, t.status.turn.theirs.offer('Alma'))
    await button(alma, t.status.turn.end).click()
    await says(bruno, ended.turnOver('Alma'))
  })

  const plenty = { wood: 2, brick: 2, wool: 2, wheat: 2, ore: 0 }
  const few = { wood: 1, brick: 1, wool: 1, wheat: 0, ore: 0 }

  test('an offer replaced while somebody accepts is never closed on other terms', async ({
    api,
    loginAs,
  }) => {
    const [alma, bruno] = await deal({ api, loginAs }, 'main')
    await button(alma, t.game.screen.actions.trade).click()
    await add(alma, t.trade.give, 'wood').click()
    await add(alma, t.trade.receive, 'ore').click()
    await button(alma, form.offer).click()
    const bar = (page: Page) => button(page, offer.accept)
    const row = (page: Page) =>
      page
        .getByRole('list', { name: answers.label })
        .getByRole('listitem')
        .filter({ hasText: 'Bruno' })

    // Bruno's finger is down when the new terms arrive.
    await bar(bruno).hover()
    await expect(bar(bruno)).toBeEnabled()
    await bruno.mouse.down()
    await button(alma, offer.edit).click()
    await add(alma, t.trade.receive, 'ore').click()
    await button(alma, form.replace).click()
    await expect(
      bruno.getByRole('img', { name: '2 de mineral', exact: true }).first()
    ).toBeVisible()
    await bruno.mouse.up()
    await expect(row(alma)).toContainText(answers.thinking)

    // Both press in the same moment, again and again: the server gets them in either order. One raw
    // click each: click() would wait for the next button and press that one.
    const press = (target: Locator) => target.evaluate((node: HTMLElement) => node.click())
    const mine = alma.getByRole('article', { name: offer.yours })
    for (const resource of ['brick', 'wool', 'wheat'] as const) {
      await button(alma, offer.edit).click()
      await add(alma, t.trade.receive, resource).click()
      await expect(bar(bruno)).toBeEnabled()
      await Promise.all([press(bar(bruno)), press(button(alma, form.replace))])
      await expect(
        mine.getByRole('img', { name: t.game.resources({ [resource]: 1 }), exact: true })
      ).toBeVisible()
      await expect(row(alma)).toContainText(answers.thinking)
      await expect(bar(bruno)).toBeEnabled()
    }
  })

  test('a bluff is known only to who makes it', async ({ api, loginAs }) => {
    const [alma, bruno, celia] = await deal({ api, loginAs }, 'main', { seat_0: few }, 3)
    await button(alma, t.game.screen.actions.trade).click()
    await add(alma, t.trade.give, 'ore').click()
    await add(alma, t.trade.receive, 'wool').click()
    await says(alma, form.bluff({ ore: 1 }))
    await button(alma, form.offer).click()
    await button(bruno, offer.accept).click()
    await says(bruno, offer.accepted('Alma'))
    await says(alma, answers.cannot({ ore: 1 }))
    await expect(button(alma, answers.closeWith('Bruno'))).toHaveCount(0)
    // Celia sees an offer like any other.
    await expect(button(celia, offer.accept)).toBeEnabled()
    for (const page of [bruno, celia])
      await expect(page.getByText(/no puede pagar|le falta/i)).toHaveCount(0)
  })

  test('a seven: two discard, and the robber takes a card from one of two', async ({
    api,
    loginAs,
  }) => {
    const hands = { seat_0: plenty, seat_1: plenty, seat_2: few, seat_3: few }
    const [alma, bruno, celia] = await deal({ api, loginAs }, 'discard', hands, 3)
    await says(celia, t.status.turn.theirs.discard(['Alma', 'Bruno']))
    for (const page of [alma, bruno]) {
      await button(page, t.robber.discard.suggest).click()
      await button(page, t.robber.discard.confirm(4)).click()
      await expect(page.getByRole('dialog')).toBeHidden()
    }
    await says(bruno, t.robber.wait.moves('Alma', 'seven'))
    // The first place on this board with two or more to choose from.
    const places = alma.getByRole('group', { name: /^Lugares/ }).getByRole('button')
    const choice = alma.getByText(t.robber.move.canSteal).filter({ visible: true })
    for (let index = 0; (await choice.count()) === 0; index++) {
      await places.nth(index).press('Enter')
      await expect(button(alma, t.placing.cancel)).toBeVisible()
    }
    await button(alma, t.placing.confirmHere.robber).click()
    const victims = alma.getByRole('group', { name: t.robber.steal.ask }).getByRole('button')
    await expect(victims.nth(1)).toBeVisible()
    const victim = /^Robar a (\S+),/.exec(
      (await victims.first().getAttribute('aria-label')) ?? ''
    )?.[1]
    await victims.first().click()
    await expect(
      alma
        .getByText(/^Le robaste 1 de /)
        .filter({ visible: true })
        .first()
    ).toBeVisible()
    // The victim reads which card it was; everybody else, that there was one.
    for (const [name, page] of [
      ['Bruno', bruno],
      ['Celia', celia],
    ] as const) {
      const text = name === victim ? /^Alma te robó 1 de / : `Alma le robó una carta a ${victim}.`
      await expect(page.getByText(text).filter({ visible: true }).first()).toBeVisible()
    }
  })
})
