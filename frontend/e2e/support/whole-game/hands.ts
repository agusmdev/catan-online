/**
 * What a person does with a finger or a mouse to make each move. Every function presses what the
 * page shows, by its name on the screen, and reads nothing else.
 */
import { t } from '../../../src/i18n/es'
import { expect, gamePage, type Locator, type Page } from '../../fixtures'
import type { Move, ResourceCounts, SeatView } from '../../../src/types/play'
import { countOf, kindsOf, legalPlaces, RESOURCES } from './board'
import type { ExpansionPlay } from './expansion'

type Piece = 'road' | 'settlement' | 'city' | 'robber'
/** How long a page may take to show something. Many share the machine. */
export const PATIENCE = 20_000

export interface Hands {
  page: Page
  /** A finger: taps, no mouse. */
  touch: boolean
  /** The costs, the trades and all the cards are on the table, and not in sheets. */
  wide: boolean
  /** This person presses everything that sends a move twice, as people do who doubt that it worked. */
  doubles: boolean
  /** By seat. */
  names: string[]
  /** How many moves have left the page. */
  sent: () => number
  /** Called in the middle of a move, when the page shows something worth a picture. */
  look: (what: string) => Promise<void>
  /** The expansion of this game. */
  play: ExpansionPlay | null
  /** In a game with one: every legal move of this person now, as the engine lists them. */
  legal: Move[]
}

const { actions } = t.game.screen
export const named = (scope: Page | Locator, name: string) =>
  scope.getByRole('button', { name, exact: true })
export const inBar = (page: Page) => page.getByRole('group', { name: actions.label, exact: true })

/** Waits until a button takes a press. What it opens has come or gone by then too. */
export const settled = (target: Locator) =>
  expect
    .poll(
      () =>
        target.evaluate(
          button => !button.matches(':disabled') && !button.closest('[aria-disabled="true"]')
        ),
      { timeout: PATIENCE, intervals: [50] }
    )
    .toBe(true)

/**
 * Presses once, as a person does who sees the button. One that has just changed takes no press for half
 * a second and says so (features/game/settle.ts): nobody can mean it yet, so they are not that fast.
 */
export async function press({ page, touch }: Hands, target: Locator, sends = false) {
  await settled(target)
  if (!sends) return touch ? target.tap() : target.click()
  // Two presses, the second wherever the page is by then: that is the point of it.
  if (!touch) return target.dblclick()
  const box = await target.boundingBox()
  await target.tap()
  if (box) await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2)
}

/** Presses the button that sends the move, once: whoever has to press again found a fault. */
export async function send(hands: Hands, target: Locator) {
  const before = hands.sent()
  await press(hands, target, hands.doubles)
  await expect
    .poll(() => hands.sent() > before, { timeout: 8000, intervals: [30, 50, 100] })
    .toBe(true)
    .catch(async () => {
      // Something else took it away, such as a clock: the caller looks at what the game says.
      if (await target.isVisible()) throw new Error('a press, and no move left the page')
    })
}

/** Closes the sheets that a move leaves open. Some close by themselves, also under the finger. */
export async function tidy(hands: Hands) {
  const { page, touch } = hands
  // A question that is on its way out still hides the sheet under it from roles.
  await expect(page.getByRole('alertdialog')).toHaveCount(0)
  const open = page.locator('[role="dialog"]').filter({ visible: true })
  await expect(async () => {
    if ((await open.count()) === 0) return
    const close = named(open.last(), t.common.close)
    // Beside a 3D table that the processor draws, a tap takes seconds.
    await (touch ? close.tap({ timeout: 8000 }) : close.click({ timeout: 8000 }))
    await expect(open).toHaveCount(0, { timeout: 3000 })
  }).toPass({ timeout: 45_000 })
}

/** Points at a place once the board is still, as the eye would find it. */
async function pointAt({ page, touch }: Hands, places: string[], key: string, isLast: boolean) {
  const offered = gamePage(page).places
  await expect(async () => {
    const seen = await offered.evaluateAll(all => all.map(one => one.getAttribute('data-target')))
    expect(seen.sort(), 'the places the page offers').toEqual([...places].sort())
  }).toPass({ timeout: 10_000 })

  const target = page.locator(`[data-target="${key}"]`)
  const chosen = page.locator('[data-target][aria-pressed="true"]')
  // A finger may choose the neighbour first. The board then comes nearer, and the second tap is right.
  for (let tries = 0; tries < 3; tries++) {
    let last = { x: -1, y: -1 }
    await expect(async () => {
      const box = await target.boundingBox()
      if (!box) throw new Error(`${key} is not on the screen`)
      const now = { x: box.x + box.width / 2, y: box.y + box.height / 2 }
      const moved = Math.hypot(now.x - last.x, now.y - last.y)
      last = now
      expect(moved).toBeLessThan(0.5)
    }).toPass({ intervals: [80] })
    if (touch) await page.touchscreen.tap(last.x, last.y)
    else await page.mouse.click(last.x, last.y)
    // The place of a first step gives way to those of the next one.
    if (!isLast) return
    await expect(chosen).toHaveCount(1)
    if ((await chosen.getAttribute('data-target')) === key) break
  }
  await expect(chosen, 'the place under the finger').toHaveAttribute('data-target', key)
}

/** Chooses a place, or one after the other, among all that the page offers, and confirms it. */
export async function placeAt(
  hands: Hands,
  offered: string[][],
  keys: string[],
  confirm: string,
  what: string
) {
  for (const [step, key] of keys.entries())
    await pointAt(hands, offered[step], key, step === keys.length - 1)
  await hands.look(what)
  await send(hands, named(hands.page, confirm))
}

async function place(hands: Hands, view: SeatView, piece: Piece, key: string) {
  const { rules } = hands.play ?? {}
  // An expansion may close some of the places that the base game has.
  const offered = legalPlaces(view, piece).filter(one => {
    const [at, id] = one.split('-')
    if (piece === 'robber') return rules?.canRob?.(view.public, +id) ?? true
    if (!rules) return true
    return at === 'edge' ? rules.canPave(view.public, +id) : rules.canSettle(view.public, +id)
  })
  return placeAt(hands, [offered], [key], t.placing.confirmHere[piece], `placing-${piece}`)
}

export async function openShop(hands: Hands) {
  // On a wide table the costs lie there already while something can be bought.
  const road = named(hands.page, t.hand.buy.actionNamed('road'))
  if (!(await road.isVisible())) await press(hands, named(inBar(hands.page), actions.build))
  await expect(road).toBeVisible()
  await hands.look('shop')
}

async function openTrades(hands: Hands) {
  const button = named(inBar(hands.page), actions.trade)
  if (hands.wide && (await button.getAttribute('aria-pressed')) === 'true') {
    await press(hands, button)
    await expect(button).toHaveAttribute('aria-pressed', 'false')
  }
  await press(hands, button)
}

/** Fills both sides of an offer or a proposal, and sends it. */
async function writeTerms(hands: Hands, give: ResourceCounts, get: ResourceCounts, sends: RegExp) {
  const { page } = hands
  const side = (name: string) => page.getByRole('group', { name, exact: true })
  await expect(side(t.trade.give)).toBeVisible()
  const clear = named(page, t.trade.form.clear)
  if (await clear.isEnabled()) await press(hands, clear)
  for (const [name, terms] of [
    [t.trade.give, give],
    [t.trade.receive, get],
  ] as const) {
    for (const [index, kind] of kindsOf(hands.play?.rules).entries()) {
      for (let count = 0; count < countOf(terms, kind); count++)
        await press(hands, side(name).locator('[data-add]').nth(index))
    }
  }
  await hands.look('writing-an-offer')
  await send(hands, page.getByRole('button', { name: sends }))
}

/** Opens the list of what is open between the players, unless it is there already. */
async function find(hands: Hands, name: string): Promise<Locator> {
  const button = named(hands.page, name).first()
  if (!(await button.isVisible())) await press(hands, named(hands.page, t.trade.offer.see))
  await expect(button).toBeVisible()
  await hands.look('open-trades')
  return button
}

async function playCard(
  hands: Hands,
  view: SeatView,
  card: 'knight' | 'road_building' | 'year_of_plenty' | 'monopoly',
  choose?: (question: Locator) => Promise<void>
) {
  const { page, wide } = hands
  const count = view.public.players[view.seat].development_cards
  if (!wide) await press(hands, named(inBar(page), actions.cards(count)))
  const play = t.hand.development.playNamed(card)
  await press(hands, named(page, play))
  const question = page.getByRole('dialog', { name: t.hand.play.title(card) })
  await expect(question).toBeVisible()
  await choose?.(question)
  await hands.look(`playing-${card}`)
  await send(hands, named(question, play))
}

/** Makes one move by hand. It returns when the last press is done, not when the move counted. */
export async function perform(hands: Hands, view: SeatView, move: Move): Promise<void> {
  const { page, wide, names, look } = hands
  const game = gamePage(page)
  // In the action bar, or in the panel of the trades when that is what a wide screen shows.
  const answer = (name: string) => named(page, name).first()
  switch (move.type) {
    case 'roll_first':
    case 'roll_dice':
      return send(hands, game.roll)
    case 'end_turn':
      return send(hands, game.end)
    case 'place_settlement':
      return place(hands, view, 'settlement', `corner-${move.corner}`)
    case 'place_road':
      return place(hands, view, 'road', `edge-${move.edge}`)
    case 'move_robber':
      return place(hands, view, 'robber', `hex-${move.hex}`)
    case 'build_road':
    case 'build_settlement':
    case 'build_city': {
      const piece = move.type.slice('build_'.length) as 'road' | 'settlement' | 'city'
      const key = move.type === 'build_road' ? `edge-${move.edge}` : `corner-${move.corner}`
      await openShop(hands)
      await press(hands, named(page, t.hand.buy.actionNamed(piece)))
      return place(hands, view, piece, key)
    }
    case 'buy_development': {
      await openShop(hands)
      await press(hands, named(page, t.hand.buy.actionNamed('development')))
      const question = page.getByRole('alertdialog')
      await expect(question).toBeVisible()
      await look('buying-a-card')
      return send(hands, named(question, t.hand.buy.action.development))
    }
    case 'play_knight':
      return playCard(hands, view, 'knight')
    case 'play_road_building':
      return playCard(hands, view, 'road_building')
    case 'play_year_of_plenty':
      return playCard(hands, view, 'year_of_plenty', async question => {
        for (const [index, resource] of RESOURCES.entries())
          for (let count = 0; count < move.cards[resource]; count++)
            await press(hands, question.locator('[data-add]').nth(index))
      })
    case 'play_monopoly':
      return playCard(hands, view, 'monopoly', question => {
        const radio = page.getByRole('radio', { name: t.game.resource[move.resource], exact: true })
        return press(hands, question.locator('label').filter({ has: radio }))
      })
    case 'discard': {
      const add = page.locator('[data-add]')
      const again = named(inBar(page), actions.discard)
      await expect(add.first().or(again).first()).toBeVisible()
      // Who closed the sheet to look at the board opens it again.
      if (!(await add.first().isVisible())) await press(hands, again)
      const kinds = kindsOf(hands.play?.rules)
      await expect(add).toHaveCount(kinds.length)
      await look('discard')
      for (const [index, kind] of kinds.entries())
        for (let count = 0; count < countOf(move.cards, kind); count++)
          await press(hands, add.nth(index))
      return send(hands, game.discard)
    }
    case 'steal': {
      const count = view.public.players[move.seat].resource_cards
      await expect(game.steal.first()).toBeVisible()
      await look('steal')
      return send(hands, named(page, t.robber.steal.from(names[move.seat], count)))
    }
    case 'trade_supply': {
      await openTrades(hands)
      const placeOf = (kind: string) =>
        kindsOf(hands.play?.rules).findIndex(resource => resource === kind)
      const option = (group: string, index: number) =>
        page
          .locator('label')
          .filter({ has: page.locator(`input[name="${group}"]`) })
          .nth(index)
      // A partner may only trade with the bank (R-BIG-10), and has nothing to choose from.
      const tab = page.getByRole('tab', { name: t.trade.tabs.supply, exact: true })
      await expect(tab.or(option('supply-give', 0)).first()).toBeVisible()
      if (await tab.isVisible()) await press(hands, tab)
      await press(hands, option('supply-give', placeOf(move.give)))
      const rates = view.public.players[view.seat].rates[move.give] ?? []
      // With one rate there is nothing to choose.
      if (rates.length > 1) await press(hands, option('supply-rate', rates.indexOf(move.rate)))
      await press(hands, option('supply-get', placeOf(move.get)))
      await look('supply-trade')
      const count = hands.play?.rules.tradeGives?.(view.public, move.get) ?? 1
      const terms = [{ [move.give]: move.rate }, { [move.get]: count }] as const
      await send(hands, named(page, t.trade.supply.swapFor(...terms)))
      // The panel stays open for another one.
      const title = page.getByRole('region', { name: t.game.screen.trade.title, exact: true })
      if (wide && (await title.isVisible())) await press(hands, named(title, t.common.close))
      return
    }
    case 'offer_trade': {
      await openTrades(hands)
      const { offer, replace } = t.trade.form
      return writeTerms(hands, move.give, move.get, new RegExp(`^(${offer}|${replace})$`))
    }
    case 'propose_trade': {
      const { phase } = view.public
      const isRequest = phase.type === 'main' && phase.trade.offer?.type === 'request'
      const { propose, otherLabel } = t.trade.offer
      await look('asked')
      await press(hands, answer(isRequest ? propose : otherLabel))
      const { form } = t.trade
      const quick = named(page, form.quickNamed(move.give, move.get))
      await expect(page.getByRole('group', { name: t.trade.give, exact: true })).toBeVisible()
      if (await quick.isVisible()) {
        await look('quick-proposals')
        return send(hands, quick)
      }
      return writeTerms(
        hands,
        move.give,
        move.get,
        new RegExp(`^(${form.propose}|${form.replaceProposal})$`)
      )
    }
    case 'accept_trade':
      await look('asked')
      return send(hands, answer(t.trade.offer.accept))
    case 'decline_trade':
      await look('asked')
      return send(hands, answer(t.trade.offer.decline))
    case 'cancel_offer':
      return send(hands, await find(hands, t.trade.offer.withdraw))
    case 'withdraw_proposal':
      return send(hands, await find(hands, t.trade.proposal.withdraw))
    case 'confirm_trade':
      return send(hands, await find(hands, t.trade.answers.closeWith(names[move.seat])))
    case 'expansion':
      return hands.play!.perform(hands, view, move)
  }
}
