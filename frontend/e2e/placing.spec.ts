/**
 * Placing roads, settlements, cities and the robber, on the page for developers: real games that the
 * rules engine plays in the browser from a seed. What the page's pretended server says to a move is
 * part of its address.
 */
import { t } from '../src/i18n/es'
import { test, expect, gamePage, type Locator, type Page } from './fixtures'

const text = t.placing
type Moment = keyof typeof text.dev.moments
type Answer = keyof typeof text.dev.answers

const board = (page: Page) => page.getByRole('region', { name: t.board.label })
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const places = (page: Page) => board(page).getByRole('group', { name: /^Lugares/ })
const offered = (page: Page) => places(page).getByRole('button')
/** The piece whose move is on its way. */
const pending = (page: Page) => board(page).locator('[data-pending] [data-sprite]').last()
const trial = (page: Page) => places(page).locator('[aria-pressed="true"]')
/** What the bar says, and nothing else on the page with these words. */
const asks = (page: Page, words: string) => gamePage(page).asks(words)
const sent = (page: Page, moves: number) =>
  expect(page.getByText(text.dev.sent(moves), { exact: true })).toBeVisible()
const piecesOf = (page: Page, sprite: string) =>
  board(page).locator(
    `[data-piece] [data-sprite^="pieces/${sprite}-blue"]:not([data-sprite$="-shadow"])`
  )

async function open(page: Page, moment: Moment, answer: Answer = 'yes') {
  await page.goto(`/dev/construir?moment=${moment}&answer=${answer}`)
  await expect(page.getByText(text.dev.sent(0), { exact: true })).toBeVisible({ timeout: 20_000 })
}

/** The box of an element once it has stopped moving. */
async function settledBox(element: Locator) {
  const box = async () => {
    const found = await element.boundingBox()
    if (!found) throw new Error('not on screen')
    return found
  }
  // Not measured here: the first try comes at once, and a board that is about to move looks still.
  let last = { x: 0, y: 0, width: 0, height: 0 }
  await expect(async () => {
    const before = last
    last = await box()
    expect(Math.hypot(last.x - before.x, last.y - before.y)).toBeLessThan(0.5)
  }).toPass({ intervals: [120] })
  return last
}

type Way = 'touch' | 'mouse'
/** Points at the middle of a place, as a person does: the board decides which one it was. */
async function point(page: Page, way: Way, place: Locator) {
  const { x, y, width, height } = await settledBox(place)
  if (way === 'touch') await page.touchscreen.tap(x + width / 2, y + height / 2)
  else await page.mouse.click(x + width / 2, y + height / 2)
  await expect(trial(page)).toHaveCount(1)
}

const FORMS = [
  { width: 360, height: 740, way: 'touch' },
  { width: 768, height: 1024, way: 'touch' },
  { width: 1440, height: 900, way: 'mouse' },
] as const

for (const { width, height, way } of FORMS) {
  test.describe(`by ${way} at ${width} px`, () => {
    test.use({ viewport: { width, height }, hasTouch: way === 'touch' })

    test('the whole setup: a settlement and its road, twice', async ({ page }) => {
      await open(page, 'setup')
      for (const round of [1, 2] as const) {
        await expect(asks(page, text.ask.setupSettlement(round))).toBeVisible()
        await point(page, way, offered(page).nth(11))
        await sent(page, round * 2 - 2)

        // The bar says what the corner produces, and covers neither the place nor its neighbours.
        await expect(page.getByRole('list', { name: text.yields, exact: true })).toBeVisible()
        const confirm = button(page, text.confirmHere.settlement)
        const place = await settledBox(trial(page))
        const bar = await confirm.boundingBox()
        expect(place.y + place.height).toBeLessThan(bar?.y ?? 0)
        expect(place.x).toBeGreaterThanOrEqual(0)
        expect(place.x + place.width).toBeLessThanOrEqual(width)
        expect(bar?.height).toBeGreaterThanOrEqual(44)
        await confirm.click()

        await expect(asks(page, text.ask.setupRoad)).toBeVisible()
        await expect(piecesOf(page, 'settlement')).toHaveCount(round)
        await point(page, way, offered(page).first())
        await button(page, text.confirmHere.road).click()
        await expect(piecesOf(page, 'road')).toHaveCount(round)
        await sent(page, round * 2)
      }
    })

    for (const piece of ['road', 'settlement', 'city'] as const) {
      test(`a ${piece}: a trial taken back, then one that is built`, async ({ page }) => {
        await open(page, 'main')
        const before = await piecesOf(page, piece).count()
        await button(page, t.game.piece[piece]).click()
        await expect(asks(page, text.ask[piece])).toBeVisible()
        await expect(page.getByRole('group', { name: text.cost, exact: true })).toBeVisible()
        await point(page, way, offered(page).first())
        await button(page, text.cancel).click()
        await expect(places(page)).toHaveCount(0)
        await expect(button(page, text.confirmHere[piece])).toHaveCount(0)
        await expect(piecesOf(page, piece)).toHaveCount(before)
        await sent(page, 0)

        await button(page, t.game.piece[piece]).click()
        await point(page, way, offered(page).first())
        await button(page, text.confirmHere[piece]).click()
        await expect(piecesOf(page, piece)).toHaveCount(before + 1)
        await expect(places(page)).toHaveCount(0)
        await sent(page, 1)
      })
    }

    test('both free roads', async ({ page }) => {
      await open(page, 'free')
      const before = await piecesOf(page, 'road').count()
      await button(page, t.game.card.road_building).click()
      for (const left of [2, 1]) {
        await expect(asks(page, text.ask.freeRoads(left))).toBeVisible()
        // The rules ask for them: there is nothing to give up.
        await expect(button(page, text.cancel)).toHaveCount(0)
        await point(page, way, offered(page).first())
        await expect(page.getByText(text.free, { exact: true })).toBeVisible()
        await button(page, text.confirmHere.road).click()
        await expect(piecesOf(page, 'road')).toHaveCount(before + 3 - left)
      }
      await expect(places(page)).toHaveCount(0)
      await sent(page, 3)
    })
  })
}

test.describe('with a finger', () => {
  test.use({ viewport: { width: 360, height: 740 }, hasTouch: true })

  test('another tap moves the trial, and a double tap on the button sends one move', async ({
    page,
  }) => {
    await open(page, 'setup', 'slow')
    await point(page, 'touch', offered(page).nth(20))
    const first = await trial(page).getAttribute('aria-label')
    await point(page, 'touch', offered(page).nth(22))
    await expect(trial(page)).not.toHaveAttribute('aria-label', first ?? '')
    const { x, y, width, height } = await settledBox(button(page, text.confirmHere.settlement))
    await page.touchscreen.tap(x + width / 2, y + height / 2)
    await page.touchscreen.tap(x + width / 2, y + height / 2)
    // It looks built at once, and nothing else can be chosen meanwhile.
    await expect(pending(page)).toBeVisible()
    await expect(asks(page, text.sending.settlement)).toBeVisible()
    await expect(places(page)).toHaveCount(0)
    await expect(piecesOf(page, 'settlement')).toHaveCount(1)
    await expect(pending(page)).toHaveCount(0)
    await sent(page, 1)
  })

  test('a tap on a place starts building what fits there', async ({ page }) => {
    await open(page, 'main')
    const cities = await piecesOf(page, 'city').count()
    const { x, y, width, height } = await settledBox(piecesOf(page, 'settlement').first())
    await expect(places(page)).toHaveCount(0)
    await page.touchscreen.tap(x + width / 2, y + height * 0.6)
    // For who cannot see it, the bar also names the place.
    const chosen = await trial(page).getAttribute('aria-label')
    await expect(asks(page, `${text.trial.city} ${chosen}.`)).toBeVisible()
    await button(page, text.confirmHere.city).click()
    await expect(piecesOf(page, 'city')).toHaveCount(cities + 1)
    await sent(page, 1)
  })
})

test('the last free road, or a card that finds no place', async ({ page }) => {
  await open(page, 'free_one')
  await button(page, t.game.card.road_building).click()
  await expect(asks(page, text.ask.freeRoads(1))).toBeVisible()
  await point(page, 'mouse', offered(page).first())
  await button(page, text.confirmHere.road).click()
  await expect(piecesOf(page, 'road')).toHaveCount(15)
  await expect(places(page)).toHaveCount(0)

  await open(page, 'free_none')
  await button(page, t.game.card.road_building).click()
  await expect(page.getByText(text.noFreeRoad, { exact: true })).toBeVisible()
  await expect(places(page)).toHaveCount(0)
  // Asked for all the same, it says why not.
  await button(page, t.game.piece.road).click()
  await expect(asks(page, t.hand.buy.noneLeft('road'))).toBeVisible()
  await button(page, text.close).click()
  await expect(asks(page, t.hand.buy.noneLeft('road'))).toHaveCount(0)
})

test('a refused move takes the piece away, and the player chooses again', async ({ page }) => {
  for (const [answer, reason] of [
    ['no', text.dev.illegal],
    ['late', text.dev.outOfDate],
  ] as const) {
    await open(page, 'setup', answer)
    await point(page, 'mouse', offered(page).nth(20))
    await button(page, text.confirmHere.settlement).click()
    await expect(page.getByText(reason, { exact: true })).toBeVisible()
    await expect(trial(page)).toHaveCount(0)
    await expect(pending(page)).toHaveCount(0)
    await expect(button(page, text.confirmHere.settlement)).toHaveCount(0)
    await expect(offered(page)).not.toHaveCount(0)
    // After a refusal nothing is built; after the clock, what the clock chose.
    await expect(piecesOf(page, 'settlement')).toHaveCount(answer === 'no' ? 0 : 1)
  }
})

test('when the time runs out the trial goes away and says so', async ({ page }) => {
  await open(page, 'main')
  await button(page, t.game.piece.road).click()
  await point(page, 'mouse', offered(page).first())
  await button(page, text.dev.expire).click()
  await expect(page.getByText(text.gone, { exact: true })).toBeVisible()
  await expect(places(page)).toHaveCount(0)
  await expect(button(page, text.confirmHere.road)).toHaveCount(0)
  await sent(page, 0)
})

test('the mouse tries a place before it chooses: the bar tells what it gives', async ({ page }) => {
  await open(page, 'setup')
  const place = await settledBox(offered(page).nth(20))
  await expect(page.getByRole('list', { name: text.yields, exact: true })).toHaveCount(0)
  await page.mouse.move(place.x + place.width / 2, place.y + place.height / 2)
  await expect(page.getByRole('list', { name: text.yields, exact: true })).toBeVisible()
  await expect(trial(page)).toHaveCount(0)
  await page.mouse.click(place.x + place.width / 2, place.y + place.height / 2)
  await page.keyboard.press('Escape')
  await expect(trial(page)).toHaveCount(0)
  await sent(page, 0)
  await page.mouse.click(place.x + place.width / 2, place.y + place.height / 2)
  await expect(trial(page)).toHaveCount(1)
  await page.keyboard.press('Enter')
  await expect(asks(page, text.ask.setupRoad)).toBeVisible()
  await sent(page, 1)
})

test('the keyboard alone builds: choose, Enter, Enter', async ({ page }) => {
  await open(page, 'main')
  const before = await piecesOf(page, 'road').count()
  await button(page, t.game.piece.road).focus()
  await page.keyboard.press('Enter')
  await expect(offered(page).first()).toBeFocused()
  await page.keyboard.press('Escape')
  await expect(places(page)).toHaveCount(0)

  await button(page, t.game.piece.road).focus()
  await page.keyboard.press('Enter')
  await expect(offered(page).first()).toBeFocused()
  await page.keyboard.press('ArrowRight')
  await expect(offered(page).nth(1)).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(offered(page).nth(1)).toHaveAttribute('aria-pressed', 'true')
  await sent(page, 0)
  await page.keyboard.press('Enter')
  await expect(piecesOf(page, 'road')).toHaveCount(before + 1)
  await sent(page, 1)
})

test('the robber moves with the same bar', async ({ page }) => {
  await open(page, 'robber')
  await expect(asks(page, t.robber.move.ask('seven'))).toBeVisible()
  await point(page, 'mouse', offered(page).nth(5))
  await button(page, text.confirmHere.robber).click()
  await expect(places(page)).toHaveCount(0)
  await sent(page, 1)
})
