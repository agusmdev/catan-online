/**
 * Murallas y Estandartes: first the screen over the examples of /dev/murallas, where nobody answers a
 * move and a spec reads what the page would send. Then games on the real server, made in
 * support/murallas.ts.
 */
import { later, t } from '../src/i18n/es'
import type { GameStatistics, ReplayPage } from '../src/types/finished-game'
import {
  authHeaders,
  createGuest,
  expect,
  gamePage,
  storeFinishedGame,
  test,
  type APIRequestContext,
  type Page,
  type TestUser,
} from './fixtures'
import { readState } from './support/game-state'
import {
  ask,
  goOnFrom,
  handOf,
  hold,
  MURALLAS,
  startRoom,
  wallsOf,
  type WallsState,
} from './support/murallas'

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
    for (const said of [siege.next(1, true, 1), siege.versus(9, 5), siege.sacked(4)])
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

  test('the strip and the sheet say what the reader can do about the siege', async ({ page }) => {
    const { advice, adviceShort } = words.siege
    // The own city: the wall and a banner together are just enough.
    await open(page, 'llena')
    const ways = [
      { type: 'wall' as const, value: 3 },
      { type: 'banner' as const, value: 1 },
    ]
    await expect(strip(page)).toContainText(adviceShort.save(4, ways, true))
    await strip(page).click()
    const sheet = page.getByRole('dialog', { name: text.name })
    await expect(sheet.getByText(advice.save(ways, true, false))).toBeVisible()
    // The city of a rival, whom nobody else helps enough.
    await open(page, 'turno')
    await expect(strip(page)).toContainText(adviceShort.take_laurel(3, false))
    await strip(page).click()
    await expect(sheet.getByText(advice.take_laurel(3, false))).toBeVisible()
    // Who has played before the last round can do nothing any more, and is told nothing to do.
    await open(page, 'tarde')
    await expect(strip(page)).toContainText(words.siege.versus(6, 3))
    await expect(strip(page)).not.toContainText(adviceShort.take_laurel(3, false))
    // Beside the board the strip is narrow: the advice has lines of its own there.
    await page.setViewportSize({ width: 1024, height: 768 })
    await open(page, 'turno')
    await expect(strip(page).getByText(advice.take_laurel(3, false), { exact: true })).toBeVisible()
    await page.setViewportSize(PHONE)
    // With six players a round is worth two days.
    await open(page, 'seis')
    expect(await strip(page).textContent()).toContain(words.siege.next(3, true, 2))
  })

  test('the help is a screen and a half at most, and begins with the siege', async ({ page }) => {
    await open(page, 'turno')
    await strip(page).click()
    const help = page.locator('[data-help]')
    await expect(help.getByRole('heading', { level: 4 }).first()).toHaveText(
      words.help.ideas.siege.title
    )
    expect((await help.boundingBox())!.height).toBeLessThanOrEqual(1.5 * PHONE.height)
  })

  test('before the first city and after the last campaign', async ({ page }) => {
    await open(page, 'tranquila')
    expect(await strip(page).textContent()).toContain(words.siege.nobody)
    await expect(page.locator('[data-named]')).toHaveCount(0)
    await button(page, words.cities.button).click()
    await expect(panel(page, words.cities.title).getByText(words.cities.empty)).toBeVisible()
    await open(page, 'final')
    await expect(strip(page)).toContainText(words.siege.goal(12))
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

  test('the buttons of the edicts stand under each other, also after a long price', async ({
    page,
  }) => {
    for (const moment of ['turno', 'llena', 'ventajas', 'pobre', 'seis']) {
      await open(page, moment)
      await edicts(page).click()
      const buttons = panel(page, words.board.title).getByRole('button', {
        name: new RegExp(`^${words.board.proclaim}`),
      })
      await expect(buttons).toHaveCount(3)
      const ends = await buttons.evaluateAll(all =>
        all.map(one => (one as HTMLElement).offsetLeft + (one as HTMLElement).offsetWidth)
      )
      expect(new Set(ends).size, moment).toBe(1)
    }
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
  await expect(page.getByText(words.siege.fallsShort(4))).toBeVisible()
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
  // A ruin with quarters and a landmark, which are closed there.
  await expect(board.getByRole('listitem').filter({ hasText: /barrios cerrados: / })).toHaveCount(1)
  await expect(
    board.getByRole('listitem').filter({ hasText: `cerrado: ${words.landmarks.works}` })
  ).toHaveCount(1)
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
  for (const sound of ['quarter', 'wall', 'march', 'raid-day', 'defence-holds', 'sack', 'laurel'])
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

test('with six players the siege takes two lines of a small phone, and no more', async ({
  page,
}) => {
  await page.setViewportSize(PHONE)
  await open(page, 'seis')
  expect((await strip(page).boundingBox())!.height).toBeLessThanOrEqual(48)
})

test('on a wide table the panel of the siege leaves the tools of the board free', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  for (const moment of ['llena', 'seis']) {
    await open(page, moment)
    // A press that something covers fails.
    for (const tool of await page
      .locator('[data-board-tools] button:not([aria-disabled=true])')
      .all())
      await tool.click({ trial: true })
  }
})

test('the nine piles of the supply lie on their tray', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, 'turno')
  const piles = page.locator('[data-bank] [data-bank]')
  await expect(piles).toHaveCount(9)
  const tray = (await page.locator('[data-bank=""]').boundingBox())!
  for (const pile of await piles.all()) {
    const { x, width } = (await pile.boundingBox())!
    expect(x).toBeGreaterThanOrEqual(tray.x)
    expect(x + width).toBeLessThanOrEqual(tray.x + tray.width)
  }
})

test('on a plate of a wide table the numbers of the expansion stay together', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, 'llena')
  const notes = await page.locator('[data-plate] [data-note="spare"]').evaluateAll(all =>
    all.map(note => {
      const boxes = [...note.children].map(one => one.getBoundingClientRect())
      const gaps = boxes.slice(1).map((box, index) => box.left - boxes[index].right)
      return { tops: new Set(boxes.map(({ top }) => Math.round(top))).size, gaps }
    })
  )
  expect(Math.max(...notes.map(({ gaps }) => gaps.length))).toBeGreaterThan(1)
  for (const { tops, gaps } of notes) {
    expect(tops).toBe(1)
    for (const gap of gaps) expect(Math.round(gap)).toBe(8)
  }
})

test('on a small phone the hand is in the window, and the numbers of a plate are one line', async ({
  page,
}) => {
  await page.setViewportSize(PHONE)
  // The style of the row looks for the note, so a player with nothing to say has one too.
  await open(page, 'tranquila')
  await expect(page.locator('.t3-stats')).toHaveCount(2)
  await expect(page.locator('.t3-stats [data-note="spare"]')).toHaveCount(2)
  for (const moment of ['turno', 'llena', 'seis', 'mirar']) {
    await open(page, moment)
    const rows = await page
      .locator('.t3-stats')
      .evaluateAll(all => all.map(row => (row as HTMLElement).offsetHeight))
    expect(rows.length).toBeGreaterThan(1)
    for (const height of rows) expect(height, moment).toBeLessThanOrEqual(24)
    if (moment === 'mirar') continue
    // With six players the turn has four lines here, and still every card shows its number.
    const [hand, bar] = await Promise.all(
      ['[data-hand]', '[data-bar]'].map(
        async one => (await page.locator(one).last().boundingBox())!
      )
    )
    expect(bar.y - hand.y, moment).toBeGreaterThan(48)
  }
})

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

test('every number that the texts and panels say is that of the rules engine', async ({ page }) => {
  await page.goto('/dev/murallas')
  const said = JSON.parse((await page.getByTestId('rules').textContent()) ?? '')
  expect(said).toEqual(await ask('rules'))
})

// ---------------------------------------------------------------------------------------------------

type LoginAs = (user: TestUser) => Promise<Page>

/** A person at a real game that goes on from this position, with bots in the other seats. */
async function play(
  { api, loginAs }: { api: APIRequestContext; loginAs: LoginAs },
  position: string[],
  change?: (state: WallsState) => void
) {
  const user = await createGuest(api)
  const { game } = await startRoom(api, user)
  await goOnFrom(game, position, change)
  const page = await loginAs(user)
  await page.goto(`/partida/${game}`)
  await expect(boardOf(page)).toBeVisible()
  return { game, page, user }
}

/** The end of the own turn begins a round: the raid goes on by a day. */
const endsTheRound = (state: WallsState) => {
  state.phase.turn.first = 1
}
/** What an attack to come would do, in the panel and in the strip. */
const pending =
  /Va por|señalará|Sin ciudad señalada|Hoy (cae|resiste)|Fuerza \d+ contra defensa|(Cae|Resiste) ·|^(Cae|Resiste)$/
const CITY = { named: 44, plain: 45 }
const me = { name: '', me: true }
/** Sends the piece on trial. */
const place = (page: Page, action: string) => button(page, t.placing.here(action))
/** Here the panel of the siege is whole. */
const WIDE = { viewport: { width: 1440, height: 900 } }

test('a room with bots: the host starts it, and the raid is on the table from the start', async ({
  api,
  loginAs,
}) => {
  const ana = await createGuest(api)
  const { room_id } = (await (
    await api.post('/rooms', {
      headers: authHeaders(ana),
      data: { board: 'variable', players: 3, turn_seconds: 90, bots: 'easy', expansion: MURALLAS },
    })
  ).json()) as { room_id: string }
  const page = await loginAs(ana)
  await page.goto(`/sala/${room_id}`)
  for (const left of [2, 1]) {
    const add = page.getByRole('button', { name: new RegExp(`^${t.room.seats.addBot}`) })
    await expect(add).toHaveCount(left)
    await add.first().click()
  }
  await page.getByRole('button', { name: t.room.begin.action }).click()
  await expect(page).toHaveURL(`/partida/${room_id}`)
  await expect(boardOf(page)).toBeVisible()
  await expect(page.getByText(words.siege.nobody)).toBeVisible()
  await expect(gamePage(page).roll).toBeVisible()
  await edicts(page).click()
  await expect(panel(page, words.board.title).getByText(words.board.blocked.waiting)).toHaveCount(3)
})

test.describe('a real turn on a phone', () => {
  test.use({ viewport: PHONE })

  test('make, open, wall, recruit, march and an edict without a target', async ({
    api,
    loginAs,
  }) => {
    const { game, page } = await play({ api, loginAs }, ['with_edict', 'full_kilns'], state => {
      state.expansion.turn.worked = []
      hold(state, 0, { wood: 3, brick: 1, wool: 1, wheat: 4, ore: 1, tile: 1 })
    })
    const { cities, piece, board } = words
    await button(page, cities.button).click()
    const sheet = panel(page, cities.title)
    const plain = sheet.locator(`[data-city="${CITY.plain}"]`)
    await plain.getByRole('button', { name: new RegExp(`^${cities.make('ale')}`) }).click()
    await expect(plain.getByText(cities.worked)).toBeVisible()
    await plain.getByRole('button', { name: new RegExp(`^${cities.open('fair')}`) }).click()
    await expect(plain.getByText(cities.isOpen, { exact: true })).toBeVisible()
    await plain.getByRole('button', { name: new RegExp(`^${cities.wall}`) }).click()
    await expect(plain.getByText(cities.hasWall)).toBeVisible()
    await page.keyboard.press('Escape')
    expect(wallsOf(game)).toMatchObject({ quarters: { fair: [8, 44, 45] }, walls: [9, 44, 45] })

    await button(page, actions.build).click()
    await button(page, t.hand.buy.offerNamed(piece.recruit.confirm, piece.recruit.name)).click()
    await page.locator('[data-target="hex-14"]').press('Enter')
    await place(page, piece.recruit.confirm).click()
    const mine = page.locator('[data-banner$="-0"]')
    await expect(page.locator('[data-banner="14-0"]')).toBeVisible()
    const marching = await page.locator('[data-banner="14-0"]').elementHandle()

    await button(page, actions.build).click()
    await button(page, t.hand.buy.offerNamed(piece.march.confirm, piece.march.name)).click()
    await page.locator('[data-target="hex-14"]').press('Enter')
    await page.locator('[data-target="hex-16"]').press('Enter')
    await place(page, piece.march.confirm).click()
    await expect(page.locator('[data-banner="16-0"]')).toBeVisible()
    // It is the same element, so it glides there.
    expect(await marching?.getAttribute('data-banner')).toBe('16-0')
    await expect(mine).toHaveCount(2)

    await edicts(page).click()
    const { proclaimNamed, blocked } = board
    await button(page, proclaimNamed('full_kilns')).click()
    await expect(panel(page, board.title).getByText(blocked.proclaimed)).toHaveCount(3)
    await page.keyboard.press('Escape')
    await button(page, cities.button).click()
    await expect(plain.getByText(cities.ready)).toBeVisible()
    await page.keyboard.press('Escape')
    await gamePage(page).end.click()
    await expect.poll(() => readState(game).phase.turn?.active).not.toBe(0)
  })

  test('an edict with a target on the board, and one with a question', async ({ api, loginAs }) => {
    const { board, piece } = words
    const seam = await play({ api, loginAs }, ['with_edict', 'good_seam'])
    await edicts(seam.page).click()
    await button(seam.page, board.proclaimNamed('good_seam')).click()
    // The hills between both cities give 2 for each.
    const { brick } = handOf(seam.game)
    await seam.page.locator('[data-target="hex-17"]').press('Enter')
    await place(seam.page, piece.good_seam.confirm).click()
    await expect.poll(() => handOf(seam.game).brick).toBe(brick + 4)

    await goOnFrom(seam.game, ['with_edict', 'scouts'], ({ expansion }) => {
      expansion.raid.day = 4
    })
    await seam.page.reload()
    await edicts(seam.page).click()
    await button(seam.page, board.proclaimNamed('scouts')).click()
    const scouts = seam.page.getByRole('dialog', { name: board.dialog.title('scouts') })
    // Two days forward end where one does, so there is no way to choose them.
    await expect(scouts.getByRole('radio')).toHaveCount(3)
    await expect(scouts.getByText(board.dialog.reaches(5))).toHaveCount(1)
    const back = scouts.locator('label').filter({ hasText: board.dialog.back(2) })
    await expect(back).toContainText(board.dialog.reaches(2))
    await back.click()
    await scouts.getByRole('button', { name: board.proclaim }).click()
    await expect.poll(() => wallsOf(seam.game).raid.day).toBe(2)
    await seam.page.keyboard.press('Escape')
    await expect(strip(seam.page)).toHaveAccessibleName(new RegExp(words.siege.day(2)))
  })

  test('a feast offers no two goods that would do nothing', async ({ api, loginAs }) => {
    // The supply has only ale, and no rival has a city that could take the one that is paid.
    const { game, page } = await play({ api, loginAs }, ['with_edict', 'town_feast'], state => {
      state.expansion.walls = [CITY.named]
      state.expansion.ruins = [8, 9, 23, 25]
      hold(state, 0, { ale: 2 })
      hold(state, 1, { tile: 14 })
      hold(state, 2, { steel: 14 })
    })
    const { board } = words
    await edicts(page).click()
    await button(page, board.proclaimNamed('town_feast')).click()
    const feast = page.getByRole('dialog', { name: board.dialog.title('town_feast') })
    const [tile, ale, steel] = [0, 1, 2].map(good => feast.locator('[data-add]').nth(good))
    const isOff = (good: typeof tile, off: boolean) =>
      expect(good).toHaveAttribute('aria-disabled', `${off}`)
    for (const good of [tile, ale, steel]) await isOff(good, false)
    await tile.click()
    for (const good of [tile, steel]) await isOff(good, true)
    await isOff(ale, false)
    await ale.click()
    await feast.getByRole('button', { name: board.proclaim }).click()
    await expect.poll(() => wallsOf(game).turn.proclaimed).toBe(true)
    expect(handOf(game).ale).toBe(2)
  })

  test('an edict without its quarter costs a good more', async ({ api, loginAs }) => {
    const { game, page } = await play({ api, loginAs }, ['with_edict', 'ambush'], state => {
      const { quarters } = state.expansion
      quarters.watch = quarters.watch.filter(corner => corner !== CITY.named)
      hold(state, 0, { steel: 1 })
    })
    const { board } = words
    await edicts(page).click()
    const sheet = panel(page, board.title)
    await expect(sheet.getByText(board.blocked.good('steel', 1))).toBeVisible()
    await expect(sheet.getByText(board.dearer('watch'))).toBeVisible()

    await goOnFrom(game, ['with_edict', 'ambush'], state => {
      const { quarters } = state.expansion
      quarters.watch = quarters.watch.filter(corner => corner !== CITY.named)
      hold(state, 0, { steel: 3 })
    })
    await page.reload()
    await edicts(page).click()
    await sheet.getByRole('button', { name: board.proclaimNamed('ambush') }).click()
    await expect.poll(() => handOf(game).steel).toBe(1)
    expect(wallsOf(game).raid.ambushed).toBe(true)
  })

  test('goods are changed with the supply, and discarded after a 7', async ({ api, loginAs }) => {
    const { game, page } = await play({ api, loginAs }, ['main'])
    const { tile = 0, ore } = handOf(game)
    await button(page, actions.trade).click()
    await page.getByRole('tab', { name: t.trade.tabs.supply }).click()
    const choose = (group: string, name: string) =>
      page
        .getByRole('group', { name: group })
        .locator('label')
        .filter({ has: page.getByRole('radio', { name: new RegExp(`^${name}`) }) })
        .click()
    await choose(t.trade.supply.give, t.terms.tile.title)
    await choose(t.trade.supply.receive, t.terms.ore.title)
    await button(page, t.trade.supply.swapFor({ tile: 2 }, { ore: 1 })).click()
    await expect.poll(() => handOf(game)).toMatchObject({ ore: ore + 1 })
    expect(handOf(game).tile ?? 0).toBe(tile - 2)

    await goOnFrom(game, ['discard'])
    await page.reload()
    const { discard } = t.robber
    await expect(button(page, discard.confirm(4))).toBeDisabled()
    const add = page.locator('[data-add]')
    // In the order of the hand: five resources, and then the goods.
    for (const good of [5, 5, 6, 6]) await add.nth(good).click()
    await button(page, discard.confirm(4)).click()
    await expect.poll(() => handOf(game)).toMatchObject({ wood: 1, tile: 2, ale: 2 })
  })
})

test.describe('a real game on a wide table', () => {
  test.use(WIDE)

  test('in the last turn before the attack only what the player can do is promised', async ({
    api,
    loginAs,
  }) => {
    const { advice } = words.siege
    // The city of seat 1 lacks 2 ranks. The banners of seat 0 are three hexes away or more.
    const last =
      (day: number, wheat: number, free = 0) =>
      (state: WallsState) => {
        endsTheRound(state)
        const { expansion } = state
        Object.assign(expansion.raid, { day, attacks: 0, target: 25 })
        Object.assign(expansion, { walls: [25], ruins: [] })
        expansion.quarters.watch = [CITY.named]
        expansion.turn.free_marches = free
        expansion.banners = [
          { hex: 0, seat: 0, rank: 2 },
          { hex: 7, seat: 0, rank: 1 },
          { hex: 10, seat: 1, rank: 1 },
          { hex: 16, seat: 0, rank: 3 },
        ]
        hold(state, 0, { wood: 1, wheat })
      }
    const { game, page } = await play({ api, loginAs }, ['main'], last(5, 1))
    const promise = page.getByText(advice.take_laurel(2, false))
    await expect(page.getByText(advice.too_far(2, 0))).toBeVisible()
    await expect(promise).toHaveCount(0)
    const goOn = async (change: (state: WallsState) => void) => {
      await goOnFrom(game, ['main'], change)
      await page.reload()
    }
    // Two marches bring the company, for wheat or after the bell.
    await goOn(last(5, 2))
    await expect(promise).toBeVisible()
    await goOn(last(5, 1, 1))
    await expect(promise).toBeVisible()
    // With another turn to come it says what it takes, whatever the hand is.
    await goOn(last(3, 0))
    await expect(promise).toBeVisible()

    // The own city lacks 6.
    const own = (day: number, cards: Parameters<typeof hold>[2]) => (state: WallsState) => {
      last(day, 0)(state)
      hold(state, 0, cards)
      Object.assign(state.expansion, { walls: [], banners: [] })
      state.expansion.quarters.watch = []
      state.expansion.raid.target = CITY.named
      state.expansion.board.watch = 'levy'
    }
    await goOn(own(5, { wood: 1 }))
    await expect(page.getByText(advice.ask_help(0))).toBeVisible()
    await goOn(own(5, { wood: 1, brick: 1, wool: 1, wheat: 1, ore: 1 }))
    await expect(page.getByText(advice.ask_help(4))).toBeVisible()
    const ways = [
      { type: 'wall' as const, value: 3 },
      { type: 'banners' as const, value: 3 },
    ]
    await goOn(own(5, { wood: 1, brick: 1, wool: 3, wheat: 3, ore: 1 }))
    await expect(page.getByText(advice.save(ways, true, true))).toBeVisible()
    await goOn(own(3, { wood: 1 }))
    await expect(page.getByText(advice.save(ways, true, true))).toBeVisible()
    // Two steel are enough for both: the quarter comes first and makes the edict cheaper.
    await goOn(state => {
      own(5, { steel: 2 })(state)
      state.expansion.walls = [CITY.named]
      state.expansion.quarters = { works: [], fair: [], watch: [] }
      state.expansion.landmarks = { works: null, fair: null, watch: null }
      state.expansion.board.watch = 'ambush'
    })
    const both = [
      { type: 'watch' as const, value: 1 },
      { type: 'ambush' as const, value: 2 },
    ]
    await expect(page.getByText(advice.save(both, true, true))).toBeVisible()

    // A city on the coast with one hex has room for one banner of a player, and none under the robber.
    const coast = (isWalled: boolean, isRobbed: boolean) => (state: WallsState) => {
      last(3, 0)(state)
      state.buildings[0] = state.buildings[25]
      state.buildings[25] = null
      if (isRobbed) state.robber = 0
      state.expansion.raid.target = 0
      state.expansion.walls = isWalled ? [0] : []
      state.expansion.quarters.watch = isWalled ? [0] : []
      state.expansion.banners = [{ hex: 16, seat: 0, rank: 3 }]
    }
    const urged = page.getByText(/^(Si llevas|Para el laurel)/)
    await goOn(coast(false, false))
    await expect(page.getByText(words.siege.fallsShort(6))).toBeVisible()
    await expect(urged).toHaveCount(0)
    await goOn(coast(true, false))
    await expect(promise).toBeVisible()
    await goOn(coast(true, true))
    await expect(page.getByText(words.siege.fallsShort(2))).toBeVisible()
    await expect(urged).toHaveCount(0)
  })

  test('a city holds with the banners of another player, who takes the laurel', async ({
    api,
    loginAs,
  }) => {
    const { game, page } = await play({ api, loginAs }, ['before_the_attack'], state => {
      endsTheRound(state)
      state.phase.turn.active = 0
    })
    const saviour = { name: 'Bot (naranja)', me: false }
    await expect(page.getByText(words.siege.holdsShort(saviour))).toBeVisible()
    await gamePage(page).end.click()
    const told = words.news.attack({
      owner: me,
      laurel: saviour,
      held: true,
      strength: 6,
      defence: 7,
    })
    // Over the hand, and beside the board, where no 7 takes it away.
    await expect(page.getByText(told)).toHaveCount(2)
    expect(wallsOf(game)).toMatchObject({ laurels: [0, 0, 2], ruins: [8] })
    expect(wallsOf(game).raid.attacks).toBe(1)
  })

  test('a city falls: why, what is left of it, and what the repair costs', async ({
    api,
    loginAs,
  }) => {
    const { game, page } = await play({ api, loginAs }, ['before_the_attack'], state => {
      endsTheRound(state)
      state.phase.turn.active = 0
      state.expansion.walls = [9]
      state.expansion.banners = [{ hex: 16, seat: 0, rank: 1 }]
      // Too few cards for a 7 to ask for some.
      hold(state, 0, { wood: 1 })
    })
    await expect(page.getByText(words.siege.fallsShort(4))).toBeVisible()
    // One card pays for nothing, and there is no other turn before the attack.
    await expect(page.getByText(words.siege.advice.ask_help(0))).toBeVisible()
    await gamePage(page).end.click()
    const attack = { owner: me, laurel: null, held: false, strength: 6, defence: 2 }
    await expect(page.getByText(words.news.attack(attack)).first()).toBeVisible()
    await expect(page.getByText(words.news.bannerHome)).toBeVisible()
    await expect(page.locator('[data-sprite="murallas/ruin-blue"]')).toHaveCount(1)
    await expect(page.locator('[data-banner]')).toHaveCount(0)
    await button(page, words.cities.button).click()
    const ruin = panel(page, words.cities.title).locator(`[data-city="${CITY.named}"]`)
    await expect(ruin.getByText(words.cities.ruined)).toBeVisible()
    await expect(ruin.getByRole('button', { name: words.cities.repair })).toBeDisabled()

    await goOnFrom(game, ['main'], ({ expansion }) => {
      Object.assign(expansion, { ruins: [CITY.named], walls: [] })
      expansion.raid.target = 9
    })
    await page.reload()
    await button(page, words.cities.button).click()
    await ruin.getByRole('button', { name: new RegExp(`^${words.cities.repair}`) }).click()
    await expect(ruin.getByText(words.cities.isOpen, { exact: true })).toHaveCount(3)
    expect(wallsOf(game).ruins).toEqual([])
  })

  test('13 points win at once, and the results say what they are made of', async ({
    api,
    loginAs,
  }) => {
    const { page } = await play({ api, loginAs }, ['main'], state => {
      const { expansion } = state
      expansion.quarters = { works: [44, 45], fair: [44, 45], watch: [44] }
      expansion.landmarks = { works: 44, fair: 45, watch: null }
      Object.assign(expansion, { laurels: [1, 0, 0], ruins: [] })
      Object.assign(expansion.raid, { campaign: 7, attacks: 6 })
      hold(state, 0, { steel: 3 })
    })
    await button(page, words.cities.button).click()
    const plain = panel(page, words.cities.title).locator(`[data-city="${CITY.plain}"]`)
    await plain.getByRole('button', { name: new RegExp(`^${words.cities.open('watch')}`) }).click()
    const results = page.getByRole('dialog', { name: t.game.screen.over.youWon })
    await expect(results.getByRole('img', { name: t.design.parts.points(13) })).toBeVisible()
    const had = { laurels: 1, landmarks: 2, thriving: 2, ruins: 0 }
    await expect(results.getByText(words.seat.result(had))).toBeVisible()
    // Nothing comes any more.
    await expect(page.getByText(words.siege.campaignShort(7)).first()).toBeAttached()
    await expect(page.getByText(/por ronda|con otra ronda/i)).toHaveCount(0)
    await expect(page.getByText(pending)).toHaveCount(0)
    await expect(page.getByText(words.cities.named)).toHaveCount(0)
    await expect(page.locator('[data-named]')).toHaveCount(0)
    // The results lie over the board.
    const described = boardOf(page).getByRole('listitem', { includeHidden: true })
    await expect(described.first()).toBeAttached()
    await expect(described.filter({ hasText: /señalada/ })).toHaveCount(0)
  })

  test('after an attack that ends the game its result stays, and no other is announced', async ({
    api,
    loginAs,
  }) => {
    const { page } = await play({ api, loginAs }, ['before_the_attack'], state => {
      endsTheRound(state)
      state.phase.turn.active = 0
      const { expansion } = state
      Object.assign(expansion, { walls: [25], ruins: [], laurels: [0, 2, 0] })
      // Seat 1 holds its city alone. That is its third laurel, and it wins as its turn starts.
      expansion.banners = [{ hex: 10, seat: 1, rank: 3 }]
      expansion.raid.target = 25
    })
    await expect(page.getByText(/^Va por/)).toBeVisible()
    await gamePage(page).end.click()
    await expect(page.getByRole('dialog')).toBeVisible()
    const held = /Resistió la ciudad de .+: fuerza 6 contra defensa 6/
    await expect(page.getByText(held).first()).toBeAttached()
    await expect(page.getByText(pending)).toHaveCount(0)
    await page.setViewportSize(PHONE)
    await expect(strip(page)).toContainText(held)
    await expect(page.getByText(pending)).toHaveCount(0)
  })

  test('after the last campaign whoever leads wins when their turn starts', async ({
    api,
    loginAs,
  }) => {
    const { page, game } = await play({ api, loginAs }, ['main'], state => {
      endsTheRound(state)
      // The ninth campaign ends with this turn, and seat 1 begins without the lead.
      Object.assign(state.expansion.raid, { campaign: 9, day: 5, attacks: 7, target: 9 })
      state.expansion.laurels = [1, 0, 0]
      // Without cards nobody has to discard after a 7, or can overtake.
      for (const seat of [0, 1, 2]) hold(state, seat, {})
    })
    await gamePage(page).end.click()
    await expect(page.getByText(words.siege.homeGoal(10), { exact: true })).toBeVisible()
    expect(wallsOf(game).raid.campaign).toBe(10)
    await expect(page.getByRole('dialog', { name: t.game.screen.over.youWon })).toBeVisible({
      timeout: 25_000,
    })
    // On a phone too the result of the last attack stays beside the end of the raid.
    await page.setViewportSize(PHONE)
    await expect(strip(page)).toContainText(words.siege.home)
    await expect(strip(page)).toContainText(/(Resistió|Cayó) \(9 contra \d+\)/)
  })
})

test('who watches a real game sees the raid and the edicts, and its moves late', async ({
  api,
  loginAs,
}) => {
  const [ana, eva] = [await createGuest(api), await createGuest(api)]
  const { game, code } = await startRoom(api, ana, { spectators: true })
  const [host, watcher] = [await loginAs(ana), await loginAs(eva)]
  await Promise.all([host.goto(`/partida/${game}`), watcher.goto(`/mirar/${code}`)])
  await expect(boardOf(watcher)).toBeVisible({ timeout: 20_000 })
  await expect(watcher.getByText(words.siege.nobody).first()).toBeAttached()
  await edicts(watcher).click()
  const board = panel(watcher, words.board.title)
  for (const card of Object.values(wallsOf(game).board) as (keyof typeof words.edicts)[])
    await expect(board.getByText(words.effect[card])).toBeVisible()
  await expect(board.getByRole('button', { name: words.board.proclaim })).toHaveCount(0)
  await button(watcher, new RegExp(`^${t.game.screen.log}`)).click()
  await gamePage(host).roll.click()
  const log = watcher.getByRole('region', { name: t.status.log.title })
  await expect(log.getByRole('listitem').filter({ hasText: ana.name }).first()).toBeVisible()
})

test('a whole game: where each point came from, and its attacks in the replay', async ({
  api,
  loginAs,
}) => {
  const ana = await createGuest(api)
  const game = await storeFinishedGame(api, [ana, null, null], { expansion: MURALLAS })
  const read = async <Answer>(path: string) =>
    (await (await api.get(path, { headers: authHeaders(ana) })).json()) as Answer
  const { seats } = await read<GameStatistics>(`/games/${game}/statistics`)
  const rules =
    await ask<Record<'laurelPoints' | 'landmarkPoints' | 'thrivingPoints', number>>('rules')
  const worth = {
    laurels: rules.laurelPoints,
    landmarks: rules.landmarkPoints,
    thriving: rules.thrivingPoints,
  }
  const page = await loginAs(ana)
  await page.goto(`/partida/${game}/resumen`)
  const standings = page.getByRole('listitem').filter({ has: page.locator('[data-points]') })
  for (const { points, murallas } of seats) {
    const own = standings
      .filter({ hasText: t.end.standings.sources(points, murallas && { ...murallas, worth }) })
      .first()
    await expect(own).toBeVisible()
    const tiles = await own
      .locator('[data-points]')
      .evaluateAll(all => all.map(tile => Number((tile as HTMLElement).dataset.points)))
    expect(tiles.reduce((sum, value) => sum + value, 0)).toBe(points.total)
  }
  for (const what of ['laurels', 'landmarks', 'thriving', 'ruins'] as const)
    await expect(
      page.getByRole('row').filter({ hasText: t.end.walls[what] }).getByRole('cell')
    ).toHaveText(seats.map(({ murallas }) => String(murallas?.[what])))

  type Step = ReplayPage['steps'][number]
  const isAttack = ({ events }: Step) =>
    events.some(
      ({ type, ...rest }) =>
        type === 'expansion' && JSON.stringify(rest).includes('"type":"raid_attacked"')
    )
  let attack: Step | undefined
  for (let from = 0, last = 0; !attack && from <= last; from += 100) {
    const some = await read<ReplayPage>(`/games/${game}/replay?from_seq=${from}&limit=100`)
    last = some.last_seq
    attack = some.steps.find(isAttack)
  }
  const phase = attack?.view.public.phase
  if (!phase || !('turn' in phase)) throw new Error('This game has no attack')
  // An attack at the start of a round is there already when its turn opens.
  await page.goto(`/partida/${game}/repeticion?turno=${phase.turn.number - 1}`)
  await expect(boardOf(page)).toBeVisible()
  // What the page opened with is old news. Seen as it happens, it says how the attack went.
  await expect(async () => {
    await button(page, t.end.replay.nextMove).click()
    await expect(page.getByText(new RegExp(`^${words.siege.last}: (Cayó|Resistió)`))).toBeVisible({
      timeout: 300,
    })
  }).toPass()
})
