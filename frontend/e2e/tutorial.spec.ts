/**
 * The tutorial, learned by doing: the real board and panels on a game that the rules engine plays in
 * the browser. Its board and dice are always the same, so places are named by their number.
 */
import { t } from '../src/i18n/es'
import { test, expect, gamePage, type Page } from './fixtures'
import { film, filmed, motion, scenes, throwInLesson } from './support/film'

const text = t.tutorial
const STEPS = 26

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
/** Also under a sheet, which hides the rest of the page from roles and not from the eye. */
const coach = (page: Page) => page.getByRole('region', { name: text.title, includeHidden: true })
const isAt = (page: Page, step: number) =>
  expect(coach(page).getByText(text.step(step, STEPS))).toBeVisible({ timeout: 15_000 })
const actions = t.game.screen.actions
const buy = t.hand.buy.actionNamed

/** Tries a place and confirms it, with the keyboard. */
async function place(page: Page, target: string) {
  await page.locator(`[data-target="${target}"]`).press('Enter')
  await gamePage(page).placePiece.press('Enter')
}
async function build(page: Page, piece: 'road' | 'settlement' | 'city', target: string) {
  await button(page, actions.build).click()
  await button(page, buy(piece)).click()
  await place(page, target)
}
async function playKnight(page: Page) {
  await button(page, actions.cards(1)).click()
  await button(page, t.hand.development.playNamed('knight')).click()
  await page
    .getByRole('dialog', { name: t.hand.play.title('knight') })
    .getByRole('button', { name: t.hand.development.playNamed('knight') })
    .click()
}

/** What moved since the film began, in order, by what a player would call it. */
const moved = {
  /** `2,3` */
  dice: async (page: Page) => (await scenes(page, 'dice')).map(({ data }) => data.values),
  /** `corner-34 own`: it only settles. `corner-22`: it comes down. */
  pieces: async (page: Page) =>
    (await scenes(page, 'piece')).map(
      ({ data }) => `${data.place}${data.own === 'true' ? ' own' : ''}`
    ),
  /** `wheat from hex-3`, for the cards that the learner got. */
  cards: async (page: Page) =>
    (await scenes(page, 'card'))
      .filter(({ data }) => data.to === 'seat-0')
      .map(({ data }) => `${data.cardShown} from ${data.from}`),
}

/** Everything that the page asks a server about a game or an account. */
function watchServer(page: Page) {
  const asked: string[] = []
  page.on('request', request => {
    if (/\/(games|rooms|auth)\b/.test(request.url())) asked.push(request.url())
  })
  page.on('websocket', socket => asked.push(socket.url()))
  return asked
}

// The whole lesson, by somebody without an account. The rivals take their time in it, close to a
// minute in all, so it is played in seven parts at once: each ends where the next one begins.
test.describe('a visitor plays the lesson on a phone', () => {
  test.use({ viewport: { width: 360, height: 740 } })

  test('from the landing page to the end of the setup', async ({ page }) => {
    const game = gamePage(page)
    const serverGames = watchServer(page)
    await page.goto('/')
    await page.getByRole('link', { name: text.enter }).click()
    await isAt(page, 1)
    await expect(button(page, text.back)).toBeDisabled()
    await film(page)
    await button(page, text.next).click()

    // The first settlements. A poor corner gets a hint and changes nothing.
    await isAt(page, 2)
    await expect(game.places).toHaveCount(3)
    const why = await coach(page).getByRole('status').textContent()
    await place(page, 'corner-45')
    await expect(coach(page).getByRole('status')).not.toHaveText(why ?? '')
    await isAt(page, 2)
    await place(page, 'corner-34')
    await isAt(page, 3)
    await place(page, 'edge-50')
    await isAt(page, 4)
    await place(page, 'corner-31')
    await isAt(page, 5)
    await place(page, 'edge-46')

    // Nothing says that a piece was lost: each one was confirmed.
    await expect(page.getByText(t.placing.gone)).toHaveCount(0)

    await isAt(page, 6)
    // The learner's pieces settle and those of the rivals come down, one by one.
    const pieces = await moved.pieces(page)
    expect(pieces).toHaveLength(12)
    expect(pieces.filter(piece => /corner|own/.test(piece))).toEqual([
      ...['corner-34 own', 'edge-50 own'],
      ...['corner-22', 'corner-33', 'corner-14', 'corner-18'],
      ...['corner-31 own', 'edge-46 own'],
    ])
    const first = (await moved.cards(page)).map(card => card.split(' ')[0])
    expect(first.sort()).toEqual(['brick', 'wood', 'wool'])
    expect(serverGames).toEqual([])
  })

  test('rolls, builds a road and ends a turn', async ({ page }) => {
    const game = gamePage(page)
    const serverGames = watchServer(page)
    await page.goto('/aprender?paso=6')
    await isAt(page, 6)
    await film(page)
    await game.roll.click()
    await isAt(page, 7)
    await button(page, text.next).click()
    await build(page, 'road', 'edge-55')
    await isAt(page, 9)
    await game.end.click()
    await isAt(page, 10)
    // The dice are those that the words of the lesson speak of, and so are the cards.
    expect(await moved.dice(page)).toEqual(['2,3', '2,4', '5,6'])
    expect(await moved.pieces(page)).toEqual(['edge-55 own'])
    expect((await moved.cards(page)).map(card => card.split(' ')[0])).toEqual([
      ...['wheat', 'wood', 'wood'],
    ])
    expect(serverGames).toEqual([])
  })

  test('trades with a player and builds a settlement', async ({ page }) => {
    const game = gamePage(page)
    const serverGames = watchServer(page)
    await page.goto('/aprender?paso=10')
    await isAt(page, 10)
    await film(page)
    await game.roll.click()
    await isAt(page, 11)
    await button(page, actions.trade).click()
    const add = (side: string, resource: string) =>
      page.getByRole('group', { name: side }).getByRole('button', { name: resource }).first()
    await add(t.trade.give, t.game.resource.wood).click()
    await add(t.trade.receive, t.game.resource.brick).click()
    await button(page, t.trade.form.offer).click()
    await isAt(page, 12)
    await page.getByRole('button', { name: /^Cerrar trato/ }).click()
    await isAt(page, 13)
    await build(page, 'settlement', 'corner-43')
    await isAt(page, 14)
    expect(await moved.dice(page)).toEqual(['4,6', '4,6', '2,3'])
    expect(await moved.pieces(page)).toEqual(['corner-43 own'])
    expect(serverGames).toEqual([])
  })

  test('trades with the supply and builds a city', async ({ page }) => {
    const serverGames = watchServer(page)
    await page.goto('/aprender?paso=14')
    await isAt(page, 14)
    await film(page)
    await button(page, actions.trade).click()
    await page.getByRole('tab', { name: t.trade.tabs.supply }).click()
    await page.getByRole('radio', { name: /^Madera: tienes 3/ }).press('Space')
    await page
      .getByRole('group', { name: t.trade.supply.receive })
      .getByRole('radio', { name: t.game.resource.wheat })
      .press('Space')
    await button(page, t.trade.supply.swapFor({ wood: 3 }, { wheat: 1 })).click()
    await isAt(page, 15)
    await build(page, 'city', 'corner-34')

    await isAt(page, 16)
    expect(await moved.dice(page)).toEqual(['5,3', '6,5'])
    expect(await moved.pieces(page)).toEqual(['corner-34 own'])
    expect(serverGames).toEqual([])
  })

  test('a seven: discards, moves the robber and steals', async ({ page }) => {
    const game = gamePage(page)
    const serverGames = watchServer(page)
    await page.goto('/aprender?paso=16')
    await isAt(page, 16)
    await film(page)
    await game.roll.click()
    await isAt(page, 17)
    for (const resource of ['wood', 'wood', 'brick', 'brick'] as const) {
      await page
        .getByRole('dialog')
        .getByRole('button', { name: new RegExp(`^Agregar ${t.terms[resource].one}`) })
        .click()
    }
    await game.discard.click()
    await isAt(page, 18)
    await place(page, 'hex-7')
    await isAt(page, 19)
    await game.steal.first().click()

    await isAt(page, 20)
    expect(await moved.dice(page)).toEqual(['3,4'])
    // The stolen card, which the thief may see.
    expect(await moved.cards(page)).toEqual([expect.stringMatching(/^(?!back).* from seat-1$/)])
    expect(serverGames).toEqual([])
  })

  test('buys a card and plays a knight', async ({ page }) => {
    const game = gamePage(page)
    const serverGames = watchServer(page)
    await page.goto('/aprender?paso=20')
    await isAt(page, 20)
    await film(page)
    await button(page, actions.build).click()
    await button(page, buy('development')).click()
    await button(page, t.hand.buy.action.development).last().click()
    await isAt(page, 21)
    await game.end.click()
    await isAt(page, 22)
    await playKnight(page)
    await isAt(page, 23)
    await place(page, 'hex-1')

    await isAt(page, 24)
    expect(await moved.dice(page)).toEqual(['1,6', '4,5', '1,1', '1,1'])
    const thefts = (await scenes(page, 'card')).filter(({ data }) => data.from === 'seat-0')
    expect(thefts.map(({ data }) => data.to)).toEqual(['seat-1'])
    // What the learner built in the many turns in between comes down at once.
    expect((await moved.pieces(page)).sort()).toEqual([
      ...['corner-31', 'corner-43'],
      ...[expect.stringMatching(/^edge-\d+$/), expect.stringMatching(/^edge-\d+$/)],
    ])
    expect(serverGames).toEqual([])
  })

  test('takes the two awards and wins with 10 points', async ({ page }) => {
    const serverGames = watchServer(page)
    await page.goto('/aprender?paso=24')
    await isAt(page, 24)
    await film(page)
    await build(page, 'road', 'edge-44')
    await isAt(page, 25)
    await playKnight(page)
    const ending = page.getByRole('dialog', { name: /^¡Ganaste!/ })
    await expect(ending).toBeVisible()
    // The results waited for the celebration.
    expect(await motion(page).locator('[data-motion=victory]').count()).toBe(0)
    expect(await moved.pieces(page)).toEqual(['edge-44 own'])
    const [award] = await scenes(page, 'award')
    expect(award.data).toMatchObject({ award: 'longest_road', to: 'seat-0' })
    expect((await scenes(page, 'victory')).map(({ data }) => data.winner)).toEqual(['0'])
    expect(serverGames).toEqual([])
    await ending.getByRole('button', { name: text.again }).click()
    await isAt(page, 1)
  })
})

// The dice are read after 380 ms, and the card of the learner lies in the hand 458 ms later.
const UNDERSTOOD = 830

test('the next words wait for the dice and the card, and a tap or a key ends that', async ({
  page,
}) => {
  await page.goto('/aprender?paso=6')
  await isAt(page, 6)
  await film(page)
  const next = text.step(7, STEPS)
  const watched = await throwInLesson(page, t.status.turn.roll, 'watch', next)
  expect(watched.ms).toBeGreaterThanOrEqual(UNDERSTOOD)
  expect(watched.waits).toEqual([true, true])
  for (const scene of (await filmed(page)).scenes) expect(scene.moves).toBe(true)
  await expect(motion(page).locator('[data-motion]')).toHaveCount(0)

  for (const doing of ['tap', 'key'] as const) {
    await button(page, text.back).click()
    await isAt(page, 6)
    const { ticks, waits } = await throwInLesson(page, t.status.turn.roll, doing, next)
    // A page has hundreds of them while the dice and the card move.
    expect(ticks).toBeLessThan(40)
    expect(waits).toEqual([true, false])
    await expect(motion(page).locator('[data-motion]')).toHaveCount(0)
  }
})

test('with reduced motion nothing flies and nobody waits', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/aprender?paso=6')
  await isAt(page, 6)
  await film(page)
  const { ticks } = await throwInLesson(page, t.status.turn.roll, 'watch', text.step(7, STEPS))
  expect(ticks).toBeLessThan(40)
  const { scenes } = await filmed(page)
  expect(scenes.map(({ data, moves }) => [data.motion, moves])).toEqual([['dice', false]])
})

test('back, skip, a reload and the way out cut a movement and leave nothing of it', async ({
  page,
}) => {
  const layer = motion(page).locator('[data-motion]')
  const roll = t.status.turn.roll
  await page.goto('/aprender?paso=6')
  await isAt(page, 6)
  const rest = await page.locator('[data-table=dice]').count()

  // Back is this step again, and it does not go on by itself later.
  await throwInLesson(page, roll, { press: text.back }, text.step(6, STEPS))
  await expect(layer).toHaveCount(0)
  await expect(page.locator('[data-table=dice]')).toHaveCount(rest)
  await expect(gamePage(page).roll).toBeEnabled()
  await page.evaluate(() => new Promise(done => setTimeout(done, 1200)))
  await isAt(page, 6)

  await throwInLesson(page, roll, { press: text.skipNamed }, text.step(7, STEPS))
  await expect(layer).toHaveCount(0)
  await page.evaluate(() => new Promise(done => setTimeout(done, 1200)))
  await isAt(page, 7)

  // The same while a rival rolls.
  await page.goto('/aprender?paso=9')
  await isAt(page, 9)
  await throwInLesson(page, t.status.turn.end, { press: text.back }, text.step(9, STEPS))
  await expect(layer).toHaveCount(0)
  await expect(gamePage(page).end).toBeEnabled()

  await gamePage(page).end.click()
  await expect(layer.first()).toBeAttached()
  await page.reload()
  await isAt(page, 9)
  await expect(layer).toHaveCount(0)

  await gamePage(page).end.click()
  await expect(layer.first()).toBeAttached()
  await coach(page).getByRole('link', { name: text.leave }).click()
  await expect(page).toHaveURL('/')
  await expect(motion(page)).toHaveCount(0)
})

test('back, skip, a reload and the way out work at any moment', async ({ page }) => {
  await page.goto('/aprender?paso=8')
  await isAt(page, 8)
  // Another move than the one of the step.
  await gamePage(page).end.click()
  await isAt(page, 8)
  await button(page, text.back).click()
  await isAt(page, 7)
  await button(page, text.back).click()
  await isAt(page, 6)
  await button(page, text.skipNamed).click()
  await isAt(page, 7)
  await expect(page).toHaveURL('/aprender?paso=7')
  await page.reload()
  await isAt(page, 7)
  await coach(page).getByRole('link', { name: text.leave }).click()
  await expect(page).toHaveURL('/')
})

test('a signed-in player gets there from home, and back', async ({ authedPage: page }) => {
  await page.goto('/home')
  await page.getByRole('link', { name: text.enter }).click()
  await expect(page).toHaveURL('/aprender')
  await isAt(page, 1)
  await coach(page).getByRole('link', { name: text.leave }).click()
  await expect(page).toHaveURL('/home')
})

for (const { width, height, large } of [
  { width: 360, height: 740, large: true },
  { width: 844, height: 390, large: false },
  { width: 768, height: 1024, large: false },
  { width: 1440, height: 900, large: false },
]) {
  test(`fits at ${width}x${height}${large ? ' with text at 200%' : ''}`, async ({ page }) => {
    await page.setViewportSize({ width, height })
    await page.goto('/aprender?paso=8')
    await isAt(page, 8)
    if (large) await page.evaluate(() => (document.documentElement.style.fontSize = '200%'))
    await expect(gamePage(page).board).toBeVisible()
    const board = await gamePage(page).board.boundingBox()
    expect(board?.height).toBeGreaterThanOrEqual(large ? 200 : 260)
    const wide = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
    expect(wide).toBeLessThanOrEqual(0)
    for (const control of await coach(page).getByRole('button').all()) {
      const box = await control.boundingBox()
      expect(Math.min(box?.width ?? 0, box?.height ?? 0)).toBeGreaterThanOrEqual(44)
    }
  })
}

for (const [width, height] of [
  [1280, 720],
  [1440, 900],
  [1920, 1080],
]) {
  test(`no plate lies on the tools of the board at ${width}x${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height })
    await page.goto('/aprender')
    await isAt(page, 1)
    await button(page, t.board.view.open).click()
    await expect(page.getByRole('dialog', { name: t.board.view.label })).toBeVisible()
  })
}
