/**
 * The rules engine in the browser, on the page for developers. The views and answers are the
 * examples of the contract, which the engine's own tests use too.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import { test, expect, type Page } from './fixtures'
import { startSiteWithSilentBackend } from './support/site'

const examples = fileURLToPath(new URL('../../contracts/examples/engine', import.meta.url))
const example = (path: string) => JSON.parse(readFileSync(`${examples}/${path}.json`, 'utf8'))
const texts = t.dev.engine

const show = (page: Page, value: unknown) =>
  page.getByLabel(texts.input).fill(JSON.stringify(value))
const press = (page: Page, name: string) => page.getByRole('button', { name }).click()

async function read(page: Page, label: string) {
  return JSON.parse(await page.getByRole('region', { name: label }).locator('pre').innerText())
}

/** The answer for the view on screen, once the engine has given it. */
async function answer(page: Page) {
  await expect.poll(async () => (await read(page, texts.answer)).status).toMatch(/ready|failed/)
  return read(page, texts.answer)
}

/** Every line the engine writes in the console. */
function engineErrors(page: Page): string[] {
  const lines: string[] = []
  page.on('console', message => {
    if (message.text().startsWith('engine:')) lines.push(message.text())
  })
  return lines
}

test('only a page that needs the engine downloads it, once, compressed and cached for good', async ({
  page,
}) => {
  const files: string[] = []
  page.on('request', request => {
    if (request.url().includes('.wasm')) files.push(request.url())
  })
  await page.goto('/login')
  await expect(page.getByLabel(t.auth.fields.password)).toBeEnabled()
  await page.goto('/dev/motor')
  await expect(page.getByRole('heading', { name: texts.title })).toBeVisible()
  expect(files).toEqual([])

  await show(page, example('View/main.owner'))
  await answer(page)
  await show(page, example('View/main.opponent'))
  await answer(page)
  expect(files).toHaveLength(1)
  expect(files[0]).toMatch(/\/assets\/engine-(?!local-)[\w-]{8,}\.wasm$/)

  const response = await page.request.get(files[0], { headers: { 'accept-encoding': 'gzip, br' } })
  const headers = response.headers()
  expect(headers['content-type']).toBe('application/wasm')
  expect(headers['cache-control']).toBe('public, max-age=31536000, immutable')
  expect(headers['content-encoding']).toBe('br')
  expect(Number(headers['content-length'])).toBeLessThan(150_000) // part of the 3 MB of the first board
})

test('the tutorial has an engine of its own, which a real game never downloads', async ({
  page,
}) => {
  const files: string[] = []
  page.on('request', request => {
    if (request.url().includes('.wasm')) files.push(new URL(request.url()).pathname)
  })
  await page.goto('/aprender')
  await expect(page.getByRole('region', { name: t.board.label })).toBeVisible()
  await expect
    .poll(() => files.some(file => /\/assets\/engine-local-[\w-]{8,}\.wasm$/.test(file)))
    .toBe(true)
})

// The examples of legal moves that belong to an example view: same seat, same position.
const PAIRS = [
  ['main.owner', 'main.owner'],
  ['setup_road', 'setup_road'],
  ['finished.owner', 'finished'],
]

test('answers each view as the contract says', async ({ page }) => {
  await page.goto('/dev/motor')
  for (const [view, legal] of PAIRS) {
    await show(page, example(`LegalMoves/${legal}`))
    const { legal: expected } = await read(page, texts.answer)
    expect(expected.seat).toBe(example(`View/${view}`).seat)

    await show(page, example(`View/${view}`))
    const ready = { status: 'ready', legal: expected, previous: null, failure: null }
    expect(await answer(page), view).toEqual(ready)
  }

  await show(page, example('View/main.spectator'))
  await expect.poll(async () => (await read(page, texts.answer)).status).toBe('none')
})

test('never gives the moves of the last view for a new one', async ({ page }) => {
  await page.goto('/dev/motor')
  await show(page, example('View/main.owner'))
  const main = await answer(page)

  // Everything the page shows from here on.
  await page.getByRole('region', { name: texts.answer }).evaluate(region => {
    const seen: string[] = []
    Object.assign(window, { seen })
    new MutationObserver(() => seen.push(region.querySelector('pre')!.innerText)).observe(region, {
      subtree: true,
      childList: true,
      characterData: true,
    })
  })
  await show(page, example('View/setup_road'))
  const setup = await answer(page)
  const seen = await page.evaluate(() => (window as unknown as { seen: string[] }).seen)

  expect(seen.map(text => JSON.parse(text))).toEqual([
    { status: 'pending', legal: null, previous: main.legal, failure: null },
    setup,
  ])
  expect(Object.keys(setup.legal.roads).map(Number)).toEqual([51, 57, 58])
})

test('arranges the legal moves for the board and the panels', async ({ page }) => {
  await page.goto('/dev/motor')
  const lookup = async (name: string) => {
    await show(page, example(`LegalMoves/${name}`))
    return (await read(page, texts.answer)).legal
  }

  const main = await lookup('main.owner')
  expect(Object.keys(main.roads).map(Number)).toEqual([36, 37, 43, 47, 52, 56, 58, 63])
  expect(main.settlements).toEqual({ 30: { type: 'build_settlement', corner: 30 } })
  expect(main.cities).toEqual({ 31: { type: 'build_city', corner: 31 } })
  expect(main).toMatchObject({
    canEndTurn: true,
    canBuyDevelopment: true,
    canCancelOffer: true,
    canRollDice: false,
    canPlay: { knight: true, road_building: false, year_of_plenty: false, monopoly: false },
    offerTrade: { type: 'offer_trade', max_each: 19 },
    discard: null,
    defaultMove: { type: 'end_turn' },
  })
  expect(main.supplyTrades).toHaveLength(4)
  expect(Object.keys(main.confirmTrade)).toEqual(['1', '2'])

  const setup = await lookup('setup_road')
  expect(setup.roads[51]).toEqual({ type: 'place_road', edge: 51 })
  expect(setup.canEndTurn).toBe(false)

  const discard = await lookup('discard')
  expect(discard.discard).toMatchObject({ type: 'discard', count: 4 })
  expect(discard.defaultMove.type).toBe('discard')

  const opponent = await lookup('main.opponent')
  expect(opponent.declineTrade).toMatchObject({ type: 'decline_trade', turn: 9 })
  expect(opponent.acceptTrade).toBeNull()
  expect(opponent.canWithdrawProposal).toBe(true)
  expect(opponent.proposeTrade.cards.wheat).toBe(2)

  const roll = await lookup('roll.invention')
  expect(roll.canRollDice).toBe(true)
  expect(roll.canPlay.year_of_plenty).toBe(true)
  expect(roll.yearOfPlenty).toHaveLength(15)
})

test('recovers from a trap, and reports it once', async ({ page }) => {
  const errors = engineErrors(page)
  const files: string[] = []
  page.on('request', request => {
    if (request.url().includes('.wasm')) files.push(request.url())
  })
  await page.goto('/dev/motor')
  await show(page, example('View/main.owner'))
  const before = await answer(page)

  for (let time = 0; time < 3; time++) {
    await press(page, texts.crash)
    await expect
      .poll(() => read(page, texts.log))
      .toEqual({ type: 'error', error: { code: 'trap', rule: null } })
    // The next calls work: a whole local game, and the answer for its view.
    await press(page, texts.localGame)
    await expect.poll(() => read(page, texts.log)).toBe('ok')
    await expect(page.getByLabel(texts.input)).toHaveValue(/"phase"/)
    expect((await answer(page)).status).toBe('ready')
  }
  await show(page, example('View/main.owner'))
  expect(await answer(page)).toEqual(before)
  expect(errors).toHaveLength(1)
  expect(errors[0]).toContain('trap')
  // The new instances come from the compiled module: neither file comes twice, though the page used
  // the engine of real games before and after the trap, and that of the tutorial for its local game.
  expect(files).toHaveLength(2)
  expect(new Set(files).size).toBe(2)
})

/** Everything the page asks for at `path`, and when. */
function requestsTo(page: Page, path: string) {
  const seen: { at: number; cacheControl: () => Promise<string | undefined> }[] = []
  page.on('request', request => {
    if (!request.url().endsWith(path)) return
    const cacheControl = async () => (await request.allHeaders())['cache-control']
    seen.push({ at: Date.now(), cacheControl })
  })
  return seen
}

const NOT_LOADED = {
  status: 'failed',
  legal: null,
  previous: null,
  failure: { code: 'not_loaded', rule: null },
}
const outdatedNote = (page: Page) =>
  page.getByRole('listitem').filter({ hasText: t.connection.outdatedNote.description })

test('goes on without the engine when its file is broken, and tries again by itself', async ({
  page,
}) => {
  const errors = engineErrors(page)
  await page.goto('/dev/motor')
  await show(page, example('View/main.owner'))
  await answer(page)

  // A real file that is not an engine: status 200, as a damaged one that the browser keeps.
  const files = requestsTo(page, '/apple-touch-icon.png')
  await page.getByLabel(texts.file).fill('/apple-touch-icon.png')
  await expect.poll(() => read(page, texts.answer)).toEqual(NOT_LOADED)
  // At once a second time past the cache, then again after growing waits, for the same view.
  await expect.poll(() => files.length).toBeGreaterThanOrEqual(4)
  const past = await Promise.all(files.slice(0, 4).map(file => file.cacheControl()))
  expect(past).toEqual([undefined, 'no-cache', 'no-cache', 'no-cache'])
  expect(files[2].at - files[1].at).toBeGreaterThan(900)
  expect(files[3].at - files[2].at).toBeGreaterThan(2900)
  expect(errors).toHaveLength(1)
  expect(errors[0]).toContain('not_loaded')

  await page.getByLabel(texts.file).fill('')
  await expect.poll(async () => (await read(page, texts.answer)).status).toBe('ready')
})

test('gives the moves of the view on screen when the connection comes back', async ({ page }) => {
  await page.goto('/dev/motor')
  await expect(page.getByRole('heading', { name: texts.title })).toBeVisible()
  await page.context().setOffline(true)
  await show(page, example('View/main.owner'))
  await expect.poll(() => read(page, texts.answer)).toEqual(NOT_LOADED)
  await page.context().setOffline(false)
  await expect.poll(async () => (await read(page, texts.answer)).status).toBe('ready')
})

test('gives up a download that stalls, and tries again', async ({ page }) => {
  test.setTimeout(60_000) // it starts a second frontend
  // The page may connect only to its own server and its backend, so here that one never answers.
  const site = await startSiteWithSilentBackend()
  try {
    await page.goto(`${site.url}/dev/motor`)
    const asked = requestsTo(page, '/engine.wasm')
    await page.getByLabel(texts.file).fill(`${site.backendUrl}/engine.wasm`)
    await show(page, example('View/main.owner'))
    await expect.poll(async () => (await read(page, texts.answer)).status).toBe('pending')
    await expect.poll(() => read(page, texts.answer), { timeout: 15_000 }).toEqual(NOT_LOADED)
    await expect.poll(() => asked.length).toBe(2)
  } finally {
    await site.stop()
  }
})

const withVersion = (version: number) => {
  const view = example('View/main.owner')
  return { ...view, public: { ...view.public, rules_version: version } }
}
const REFUSED = { code: 'unsupported_rules_version', rule: null }

function countLoads(page: Page) {
  const loads = { count: 0 }
  page.on('load', () => loads.count++)
  return loads
}

test('offers a reload for newer rules and keeps what is typed; an older game needs none', async ({
  page,
}) => {
  const loads = countLoads(page)
  await page.goto('/dev/motor')
  await show(page, withVersion(0))
  expect((await answer(page)).failure).toEqual(REFUSED)
  await expect(outdatedNote(page)).toBeHidden()

  await show(page, withVersion(2))
  await expect(outdatedNote(page)).toBeVisible()
  expect((await answer(page)).failure).toEqual(REFUSED)
  await expect(page.getByLabel(texts.input)).toHaveValue(/"rules_version":2/)
  expect(loads.count).toBe(1)

  // Closed, it stays closed for this version. The game goes on.
  const later = page.getByRole('button', { name: t.connection.outdatedNote.later })
  await later.click()
  await expect(outdatedNote(page)).toBeHidden()
  await show(page, example('View/main.owner'))
  expect((await answer(page)).status).toBe('ready')
  await show(page, { ...withVersion(2), seat: 1 })
  expect((await answer(page)).failure).toEqual(REFUSED)
  await expect(outdatedNote(page)).toBeHidden()

  await show(page, withVersion(3))
  await page.getByRole('button', { name: t.connection.outdated.action }).click()
  await expect.poll(() => loads.count).toBe(2)
})

/** Shows a view and empties the field, so that nothing typed is on the page when it is answered. */
async function showUntyped(page: Page, value: unknown) {
  await page.getByLabel(texts.input).evaluate((field: HTMLTextAreaElement) => {
    field.addEventListener('input', () => setTimeout(() => (field.value = '')), { once: true })
  })
  await show(page, value)
}

test('reloads by itself when nothing is typed, and not again for the next version', async ({
  page,
}) => {
  const loads = countLoads(page)
  await page.goto('/dev/motor')
  await showUntyped(page, withVersion(2))
  await expect.poll(() => loads.count).toBe(2)

  // Two games on two newer versions once made the page reload for ever.
  for (const version of [2, 3]) {
    await expect(page.getByRole('heading', { name: texts.title })).toBeVisible()
    await showUntyped(page, withVersion(version))
    await expect(outdatedNote(page)).toBeVisible()
    await page.getByRole('button', { name: t.connection.outdatedNote.later }).click()
    await expect(outdatedNote(page)).toBeHidden()
  }
  expect(loads.count).toBe(2)
})

test('an engine file that is gone means a page older than the last deploy', async ({ page }) => {
  const loads = countLoads(page)
  await page.goto('/dev/motor')
  await page.getByLabel(texts.file).fill('/assets/missing.wasm')
  await show(page, example('View/main.owner'))
  await expect.poll(() => read(page, texts.answer)).toEqual(NOT_LOADED)
  await expect(outdatedNote(page)).toBeVisible()
  expect(loads.count).toBe(1)
})
