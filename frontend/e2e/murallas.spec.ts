/**
 * Murallas y Estandartes on the screen, over the examples of /dev/murallas. They bring their own legal
 * moves, and nobody answers a move there: a spec reads what the screen would send. Games on the real
 * server come with the rules in the engine.
 */
import { later, t } from '../src/i18n/es'
import { expect, gamePage, test, type Page } from './fixtures'

const text = t.murallas
const { actions } = t.game.screen
let words: Awaited<ReturnType<typeof later.murallas>>
test.beforeAll(async () => {
  words = await later.murallas()
})

const button = (page: Page, name: string | RegExp) =>
  page.getByRole('button', { name, exact: typeof name === 'string' })
const boardOf = (page: Page) =>
  page.getByRole('region', { name: t.board.label, includeHidden: true })
/** The siege at a glance, and the way to the rest. */
const strip = (page: Page) => page.locator('[data-status="brief"]')
/** The three pictures that everybody always sees. */
const edicts = (page: Page) => button(page, new RegExp(`^${words.board.title}`))
const panel = (page: Page, title: string) =>
  page.getByRole('dialog', { name: title }).or(page.getByRole('region', { name: title }))

async function open(page: Page, moment: string, isBare = true) {
  await page.goto(`/dev/murallas?momento=${moment}${isBare ? '&solo=true' : ''}`)
  await expect(boardOf(page).locator('[data-sprite^="tiles/"]').first()).toBeAttached({
    timeout: 20_000,
  })
}

const sent = async (page: Page) => {
  const last = JSON.parse((await page.getByTestId('sent').textContent()) ?? '[]').at(-1)
  return last?.type === 'expansion' ? last.move.move : last
}

const PHONE = { width: 360, height: 640 }

test.describe('on a phone', () => {
  test.use({ viewport: PHONE })

  test('a good takes two taps, and a city shows all that is done in it', async ({ page }) => {
    await open(page, 'turno')
    await button(page, words.cities.button).click()
    const sheet = panel(page, words.cities.title)
    const make = sheet.getByRole('button', { name: new RegExp(`^${words.cities.make('steel')}`) })
    await make.click()
    expect(await sent(page)).toMatchObject({ type: 'make', good: 'steel' })
    // The other city has worked: it says so, and offers no work.
    await expect(sheet.getByText(words.cities.worked)).toBeVisible()

    const first = sheet.locator('[data-city]').first()
    await first
      .getByRole('button', { name: new RegExp(`^${words.cities.landmark('works')}`) })
      .click()
    expect(await sent(page)).toMatchObject({ type: 'build_landmark', quarter: 'works' })
    const fair = first.getByRole('button', { name: new RegExp(`^${words.cities.open('fair')}`) })
    await expect(fair).toBeDisabled()
    await expect(fair).toHaveAccessibleName(new RegExp(words.cities.missing({ ale: 1 })))

    const second = sheet.locator('[data-city]').nth(1)
    await second.getByRole('button', { name: new RegExp(`^${words.cities.open('works')}`) }).click()
    expect(await sent(page)).toMatchObject({ type: 'open_quarter', quarter: 'works' })
    await second.getByRole('button', { name: new RegExp(`^${words.cities.wall}`) }).click()
    expect(await sent(page)).toMatchObject({ type: 'build_wall' })
  })

  test('a ruin is repaired, and its quarters are closed', async ({ page }) => {
    await open(page, 'llena')
    await button(page, words.cities.button).click()
    const ruin = panel(page, words.cities.title)
      .locator('[data-city]')
      .filter({ hasText: words.cities.ruined })
    await expect(ruin.getByText(words.cities.isClosed, { exact: true })).toHaveCount(3)
    await ruin.getByRole('button', { name: new RegExp(`^${words.cities.repair}`) }).click()
    expect(await sent(page)).toMatchObject({ type: 'repair' })
  })

  test('the siege is on screen in words, and one tap says where the defence comes from', async ({
    page,
  }) => {
    await open(page, 'llena')
    const { siege } = words
    await expect(strip(page)).toHaveAccessibleName(
      new RegExp(`${siege.campaign(7)}.*${siege.day(5)}`)
    )
    for (const said of [siege.next(1, true), siege.versus(7, 5), siege.sacked(2)])
      expect(await strip(page).textContent()).toContain(said)
    await strip(page).click()
    const sheet = page.getByRole('dialog', { name: text.name })
    await expect(sheet.getByText(siege.goesFor({ name: '', me: true }))).toBeVisible()
    await expect(sheet.getByText(siege.banners({ name: 'Bruno', me: false }))).toBeVisible()
    await expect(sheet.getByText(siege.goal(13))).toBeVisible()
    await expect(sheet.getByRole('heading', { name: words.help.title })).toBeVisible()
  })

  test('who saves the city of another gets the laurel', async ({ page }) => {
    await open(page, 'espera')
    expect(await strip(page).textContent()).toContain(words.siege.laurel({ name: '', me: true }))
  })

  test('before the first city and after the last campaign', async ({ page }) => {
    await open(page, 'tranquila')
    expect(await strip(page).textContent()).toContain(words.siege.nobody)
    await expect(page.locator('[data-named]')).toHaveCount(0)
    await button(page, words.cities.button).click()
    await expect(panel(page, words.cities.title).getByText(words.cities.empty)).toBeVisible()
    await open(page, 'final')
    await expect(strip(page)).toContainText(words.siege.goal(11))
  })

  test('a banner is recruited and marches in two steps, with a way back', async ({ page }) => {
    await open(page, 'turno')
    const { places } = gamePage(page)
    const { recruit, march } = words.piece
    await button(page, actions.build).click()
    await button(page, t.hand.buy.offerNamed(recruit.confirm, recruit.name)).click()
    await places.first().press('Enter')
    await expect(page.getByText(recruit.trial)).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(page.getByText(recruit.trial)).toBeHidden()
    await expect(places).toHaveCount(0)

    await button(page, actions.build).click()
    await button(page, t.hand.buy.offerNamed(march.confirm, march.name)).click()
    await expect(page.getByText(march.ask)).toBeVisible()
    // Only the own banner is offered, with its rank in its name.
    await expect(places).toHaveCount(1)
    await expect(places).toHaveAccessibleName(new RegExp(`^${words.piece.own(2)}`))
    await places.press('Enter')
    await expect(page.getByText(march.askTo)).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(page.getByText(march.ask)).toBeVisible()
    await places.press('Enter')
    await places.first().press('Enter')
    await button(page, new RegExp(`^${march.confirm}`)).click()
    expect(await sent(page)).toMatchObject({ type: 'march' })
  })

  test('each edict says what it does, and asks for what it needs', async ({ page }) => {
    await open(page, 'turno')
    const { board } = words
    await edicts(page).click()
    const sheet = panel(page, board.title)
    for (const card of ['good_seam', 'town_feast', 'scouts'] as const)
      await expect(sheet.getByText(words.effect[card])).toBeVisible()

    await sheet.getByRole('button', { name: board.proclaimNamed('town_feast') }).click()
    const feast = page.getByRole('dialog', { name: board.dialog.title('town_feast') })
    const proclaim = feast.getByRole('button', { name: board.proclaim })
    await expect(proclaim).toBeDisabled()
    await feast
      .getByRole('button', { name: new RegExp(`^${t.game.resource.steel}|acero`) })
      .first()
      .click()
    await feast
      .getByRole('button', { name: /azulejos/ })
      .first()
      .click()
    await proclaim.click()
    expect(await sent(page)).toMatchObject({
      type: 'proclaim',
      edict: { type: 'town_feast', cards: ['tile', 'steel'] },
    })

    await sheet.getByRole('button', { name: board.proclaimNamed('scouts') }).click()
    const scouts = page.getByRole('dialog', { name: board.dialog.title('scouts') })
    // On day 4 it can go one day forward, never to the day of the attack.
    await expect(scouts.getByRole('radio')).toHaveCount(3)
    await scouts
      .locator('label')
      .filter({ hasText: board.dialog.back(2) })
      .click()
    await scouts.getByRole('button', { name: board.proclaim }).click()
    expect(await sent(page)).toMatchObject({
      edict: { type: 'scouts', way: 'back', days: 2 },
    })

    await sheet.getByRole('button', { name: board.proclaimNamed('good_seam') }).click()
    await expect(page.getByText(words.piece.good_seam.ask)).toBeVisible()
    await gamePage(page).places.first().press('Enter')
    await button(page, new RegExp(`^${words.piece.good_seam.confirm}`)).click()
    expect(await sent(page)).toMatchObject({ edict: { type: 'good_seam' } })
  })

  test('an edict that cannot be proclaimed says why', async ({ page }) => {
    await open(page, 'ventajas')
    await edicts(page).click()
    const sheet = panel(page, words.board.title)
    await expect(sheet.getByText(words.board.blocked.toll)).toBeVisible()
    // One that needs nothing is a single tap.
    await sheet.getByRole('button', { name: words.board.proclaimNamed('masons') }).click()
    expect(await sent(page)).toMatchObject({ edict: { type: 'masons' } })
    await open(page, 'pobre')
    await edicts(page).click()
    await expect(
      panel(page, words.board.title).getByText(words.board.blocked.proclaimed)
    ).toHaveCount(3)
  })

  test('goods are discarded, offered and changed like any card', async ({ page }) => {
    await open(page, 'descartar')
    const { discard } = t.robber
    await button(page, discard.suggest).click()
    await button(page, discard.confirm(8)).click()
    expect(await sent(page)).toMatchObject({ type: 'discard' })

    await open(page, 'oferta')
    await button(page, t.trade.offer.accept).click()
    expect(await sent(page)).toMatchObject({ type: 'accept_trade', get: { ale: 1 } })

    await open(page, 'turno')
    await button(page, actions.trade).click()
    await page.getByRole('tab', { name: t.trade.tabs.supply }).click()
    // The fair of the player gives two equal goods for one.
    await expect(
      page.getByRole('radio', { name: t.trade.supply.giveOption('tile', 3, 2) })
    ).toBeEnabled()
  })
})

test('who only watches reads the edicts and the siege', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, 'mirar')
  await expect(page.getByText(words.siege.fallsShort(2))).toBeVisible()
  await edicts(page).click()
  const sheet = panel(page, words.board.title)
  await expect(sheet.getByText(words.effect.caravan)).toBeVisible()
  await expect(sheet.getByRole('button', { name: words.board.proclaim })).toHaveCount(0)
})

test('the board in words names every city and banner', async ({ page }) => {
  await open(page, 'llena')
  const board = boardOf(page)
  await expect(
    board.getByRole('listitem').filter({ hasText: `${t.terms.banner.title} ` })
  ).toHaveCount(await page.locator('[data-banner]').count())
  await expect(board.getByRole('listitem').filter({ hasText: /señalada/ })).toHaveCount(1)
})

for (const moment of ['llena', 'seis'] as const) {
  test(`${moment}: no banner covers another, a number or the robber`, async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    await open(page, moment)
    const boxes = async (selector: string) => {
      const found = await page.locator(selector).all()
      return Promise.all(found.map(async one => (await one.boundingBox())!))
    }
    const banners = await boxes('[data-banner]')
    // A shield is narrower at its foot, and a sprite has air around it.
    const rest = await boxes('[data-sprite^="tokens/shield"]:not([data-sprite$="shadow"])')
    const robber = await boxes('[data-sprite="pieces/robber"]')
    expect(banners.length).toBeGreaterThan(8)
    const shares = (a: (typeof banners)[number], b: (typeof banners)[number]) =>
      Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x) > 3 &&
      Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y) > 3
    for (const [index, banner] of banners.entries())
      for (const other of [...banners.slice(index + 1), ...rest, ...robber])
        expect(shares(banner, other), JSON.stringify([banner, other])).toBe(false)
  })
}

test('every event has its line in the log, and sounds as it should', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, 'turno', false)
  await page.evaluate(() => {
    const heard: string[] = []
    Object.assign(window, { heard })
    window.addEventListener('comarca-sound', event =>
      heard.push((event as CustomEvent<{ sound: string }>).detail.sound)
    )
  })
  for (let step = 0; step < 12; step++) await button(page, t.dev.walls.next).click()
  const heard = () => page.evaluate(() => (window as unknown as { heard: string[] }).heard)
  for (const sound of ['branch', 'wall', 'march', 'raid-day', 'defence-holds', 'sack', 'laurel'])
    await expect.poll(heard).toContain(sound)
})

for (const [width, height] of [
  [360, 640],
  [390, 844],
  [768, 1024],
  [1440, 900],
]) {
  test(`at ${width}x${height} nothing is cut, and every control is large enough`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height })
    for (const moment of ['turno', 'llena', 'seis', 'mirar']) {
      await open(page, moment)
      const panels =
        moment === 'mirar' ? [words.board.title] : [words.board.title, words.cities.title]
      for (const title of panels) {
        await (
          title === words.board.title ? edicts(page) : button(page, words.cities.button)
        ).click()
        const sheet = panel(page, title)
        await expect(sheet).toBeVisible()
        const small = await sheet.getByRole('button').evaluateAll(all =>
          all
            // Its own size: while the sheet comes in, it is drawn a little smaller.
            .map(one => one as HTMLElement)
            .filter(one => one.offsetWidth < 44 || one.offsetHeight < 44)
            .map(one => one.textContent)
        )
        expect(small, `${moment} ${title}`).toEqual([])
        const wide = await sheet
          .locator('.overflow-y-auto')
          .first()
          .evaluate(one => one.scrollWidth - one.clientWidth)
        expect(wide, `${moment} ${title}`).toBeLessThanOrEqual(1)
        await sheet.getByRole('button', { name: t.common.close }).click()
      }
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)
      ).toBeLessThanOrEqual(0)
    }
  })
}

test('a base game loads no code of the expansion', async ({ page }) => {
  const scripts: Promise<string>[] = []
  page.on('response', response => {
    if (response.request().resourceType() === 'script')
      scripts.push(response.text().catch(() => ''))
  })
  const has = async () => (await Promise.all(scripts)).some(code => code.includes('Hornos llenos'))
  await page.goto('/dev/mesa3d?momento=turno')
  await expect(button(page, t.status.turn.end)).toBeVisible({ timeout: 20_000 })
  expect(await has()).toBe(false)
  await open(page, 'turno')
  expect(await has()).toBe(true)
})
