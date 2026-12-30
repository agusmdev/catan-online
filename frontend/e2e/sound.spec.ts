/**
 * The sounds of the table: which one plays when, the settings, and silence. The browser really
 * decodes and plays the files, and where it matters the page measures what goes to the speakers.
 * What they are like is for ears; assets/packsound measures the files themselves.
 */
import { t } from '../src/i18n/es'
import { SOUND_KEY, type SoundSettings } from '../src/types/sound'
import {
  expect,
  gamePage,
  isReady,
  playStep,
  registerUser,
  startGame,
  test,
  type Page,
} from './fixtures'
import { readState } from './support/game-state'
import { allHeard, downloads, happen, listen, names, soundsWith } from './support/sound'

const text = t.sound
const settings = (page: Page) =>
  page.evaluate(
    key => JSON.parse(localStorage.getItem(key) ?? 'null') as SoundSettings | null,
    SOUND_KEY
  )

const soundButton = (page: Page) =>
  page.getByRole('button', { name: new RegExp(`^${text.title}: `) })

/** The page of movements on the flat board, with its sounds here after one tap. */
async function openTable(page: Page) {
  const files = downloads(page)
  await page.goto('/dev/movimiento3d?level=flat')
  await expect(page.getByRole('region', { name: t.board.label })).toBeVisible()
  await expect.poll(() => files).toEqual(['effects'])
  await page.keyboard.press('Shift')
  // The first sounds may still be on their way to the speakers.
  await expect
    .poll(async () => (await happen(page, 'road', 160)).at(-1)?.outcome, { timeout: 20_000 })
    .toBe('played')
  return files
}

/** Playwright's tabs are always visible, so the test says what a hidden one would. */
const setVisibility = (page: Page, state: DocumentVisibilityState) =>
  page.evaluate(value => {
    Object.defineProperty(document, 'visibilityState', { value, configurable: true })
    document.dispatchEvent(new Event('visibilitychange'))
  }, state)

test('the dice and what they give sound at their moment, and tell no secret', async ({ page }) => {
  test.setTimeout(60_000)
  await openTable(page)

  // Two dice fall, and then the cards come: never a sound of the result before it.
  const roll = await happen(page, 'cosecha', 1400)
  expect(names(roll).slice(0, 4)).toEqual(['die-1', 'die-2', 'die-3', 'die-1'])
  expect(roll.find(({ sound }) => sound === 'deal-1')?.after).toBeGreaterThan(700)
  // Whatever the dice show, they sound alike. Without cards nothing follows.
  expect(names(await happen(page, 'siete', 900))).toEqual(['die-1', 'die-2', 'die-3', 'die-1'])
  expect(names(await happen(page, 'dados', 900))).toEqual(['die-1', 'die-2', 'die-3', 'die-1'])

  // A theft that this player sees and one that they do not: no difference to hear.
  const hidden = names(await happen(page, 'ladron', 500))
  expect(hidden).toEqual(['robber', 'take'])
  expect(names(await happen(page, 'miLadron', 500))).toEqual(hidden)
})

test('each other move sounds as what it is', async ({ page }) => {
  test.setTimeout(60_000)
  await openTable(page)
  for (const [scene, sounds] of [
    ['road', ['road']],
    ['settlement', ['settlement']],
    ['myCity', ['city']],
    ['descarte', ['discard']],
    ['trato', ['trade']],
    ['banco', ['trade']],
    ['compra', ['buy']],
    ['knight', ['play']],
    ['monopoly', ['play', 'take']],
    ['plenty', ['play', 'deal-1', 'deal-2']],
    ['ejercito', ['award']],
    ['victoria', ['victory']],
  ] as const) {
    const heard = await happen(page, scene, 800)
    expect(names(heard), scene).toEqual(sounds)
    expect(
      heard.every(({ outcome }) => outcome === 'played'),
      scene
    ).toBe(true)
  }
})

test('a tap ends the sounds of a scene with it, and many moves do not pile up', async ({
  page,
}) => {
  await openTable(page)
  const cut = await happen(page, 'cosecha', 1400, 180)
  expect(cut.filter(({ outcome }) => outcome === 'played').length).toBeLessThanOrEqual(3)
  expect(cut.filter(({ sound }) => sound.startsWith('deal')).map(({ outcome }) => outcome)).toEqual(
    expect.arrayContaining(['cut'])
  )
  expect(cut.some(({ sound, outcome }) => sound.startsWith('deal') && outcome === 'played')).toBe(
    false
  )

  // Five at once: only the last one is seen, so only that one is heard.
  await listen(page)
  await page.getByRole('button', { name: t.dev.motion3d.fast }).click()
  await expect.poll(() => soundsWith(page, 'played')).toEqual(['robber', 'take'])
})

test('the settings: clear switches with a volume each, kept on the device', async ({ page }) => {
  const files = await openTable(page)
  const button = soundButton(page)
  await expect(button).toHaveAccessibleName(text.open.on)
  await button.click()
  const sheet = page.getByRole('dialog', { name: text.title })
  const effects = sheet.getByRole('switch', { name: new RegExp(`^${text.effects}`) })
  const hall = sheet.getByRole('switch', { name: new RegExp(`^${text.hall}`) })
  const turn = sheet.getByRole('switch', { name: new RegExp(`^${text.turn}`) })
  await expect(effects).toBeChecked()
  await expect(hall).not.toBeChecked()
  await expect(turn).not.toBeChecked()
  await expect(sheet.getByRole('slider', { name: text.hallVolume })).toBeDisabled()

  // A volume says how loud it is now, when the finger lets go.
  await listen(page)
  const volume = sheet.getByRole('slider', { name: text.effectsVolume })
  await volume.press('ArrowRight')
  await expect(volume).toHaveAttribute('aria-valuetext', text.volume(65))
  await expect.poll(() => soundsWith(page, 'played')).toEqual(['settlement'])

  // The hall comes only now, and not before somebody asked for it.
  expect(files).toEqual(['effects'])
  await hall.check()
  await expect.poll(() => files).toEqual(['effects', 'hall'])
  await sheet.getByRole('slider', { name: text.hallVolume }).press('End')
  await effects.uncheck()
  expect(await settings(page)).toEqual({
    effects: false,
    effectsVolume: 65,
    hall: true,
    hallVolume: 100,
    turn: false,
  })
  await hall.uncheck()
  await sheet.getByRole('button', { name: t.common.close }).click()
  await expect(button).toHaveAccessibleName(text.open.off)
  expect(new Set((await happen(page, 'cosecha', 1300)).map(({ outcome }) => outcome))).toEqual(
    new Set(['off'])
  )

  // Off after a reload too, and then nothing is downloaded.
  files.length = 0
  await page.reload()
  await expect(button).toHaveAccessibleName(text.open.off)
  await page.keyboard.press('Shift')
  expect(new Set((await happen(page, 'cosecha', 1500)).map(({ outcome }) => outcome))).toEqual(
    new Set(['off'])
  )
  expect(files).toEqual([])
})

/** The loudest value that went to the speakers within `ms`, from 0 to 1. */
const loudest = (page: Page, ms: number) =>
  page.getByTestId('level').evaluate(
    (meter, ms) =>
      new Promise<number>(done => {
        let most = 0
        const look = setInterval(
          () => (most = Math.max(most, (meter as HTMLMeterElement).value)),
          40
        )
        setTimeout(() => {
          clearInterval(look)
          done(most)
        }, ms)
      }),
    ms
  )

/** The page remembers the loudest value that went to the speakers, also while nobody asks. */
const listenAlways = (page: Page) =>
  page.getByTestId('level').evaluate(meter => {
    const ear = { now: 0, most: 0 }
    Object.assign(window, { ear })
    setInterval(() => {
      ear.now = (meter as HTMLMeterElement).value
      ear.most = Math.max(ear.most, ear.now)
    }, 40)
  })
const ear = (page: Page) =>
  page.evaluate(() => (window as unknown as { ear: { now: number; most: number } }).ear)
const forget = (page: Page) =>
  page.evaluate(() => void ((window as unknown as { ear: { most: number } }).ear.most = 0))

test('every sound reaches the speakers, soft and unbroken, and silence is silence', async ({
  page,
}) => {
  test.setTimeout(90_000)
  await page.goto('/dev/sonidos')
  const list = page.getByTestId('heard')
  const all = Object.values(text.dev.names)
  await page.getByRole('slider', { name: text.effectsVolume }).press('End')
  await expect(list.locator('[data-outcome=played]')).toHaveCount(1, { timeout: 20_000 })
  await listenAlways(page)
  await expect.poll(async () => (await ear(page)).now).toBeLessThan(0.01)
  for (const name of all) {
    await forget(page)
    await page.getByRole('button', { name: text.dev.play(name), exact: true }).click()
    // Never silent, and never so loud that it breaks, also at the highest volume.
    const most = async () => (await ear(page)).most
    await expect.poll(most, { message: name, intervals: [50] }).toBeGreaterThan(0.05)
    // To its end, so that nothing of it counts for the next one.
    await expect.poll(async () => (await ear(page)).now, { intervals: [50] }).toBeLessThan(0.01)
    expect(await most(), name).toBeLessThan(0.99)
  }
  await expect(list.locator('[data-outcome=played]')).toHaveCount(all.length + 1)

  // The bed goes on and on, much softer than what happens on the table.
  await page.getByRole('switch', { name: new RegExp(`^${text.hall}`) }).check()
  await expect.poll(() => loudest(page, 300), { timeout: 20_000 }).toBeGreaterThan(0.004)
  expect(await loudest(page, 1500)).toBeLessThan(0.2)

  // In a tab that nobody sees there is nothing at all, and it comes back.
  await setVisibility(page, 'hidden')
  await expect.poll(() => loudest(page, 300)).toBe(0)
  await setVisibility(page, 'visible')
  await expect.poll(() => loudest(page, 300)).toBeGreaterThan(0.004)
  await page.getByRole('switch', { name: new RegExp(`^${text.hall}`) }).uncheck()
  await expect.poll(() => loudest(page, 300)).toBe(0)
})

test('a browser without audio plays the game in silence and says so', async ({ page }) => {
  await page.goto('/dev/movimiento3d?level=flat')
  await expect(page.getByRole('region', { name: t.board.label })).toBeVisible()
  // As in a browser that never had it. Any error of the page fails the test: see fixtures.ts.
  await page.evaluate(() => Reflect.deleteProperty(window, 'AudioContext'))
  await page.keyboard.press('Shift')
  const heard = await happen(page, 'cosecha', 1300)
  expect(new Set(heard.map(({ outcome }) => outcome))).toEqual(new Set(['no_audio']))
  await soundButton(page).click()
  await expect(page.getByText(text.unavailable)).toBeVisible()
})

test('my turn calls also from a hidden tab, but only who asked for it', async ({
  api,
  loginAs,
}) => {
  test.setTimeout(150_000)
  const users = [await registerUser(api), await registerUser(api), await registerUser(api)]
  const game = await startGame(api, users)
  const pages = await Promise.all(users.map(loginAs))
  await Promise.all(
    pages.map(async page => {
      await page.goto(`/partida/${game}`)
      await expect(gamePage(page).board).toBeVisible()
      await listen(page)
      await page.keyboard.press('Shift')
    })
  )
  // All roll for the first turn, again after a tie.
  await expect(async () => {
    if (readState(game).phase.type !== 'first_player') return
    for (const page of pages) {
      const { roll } = gamePage(page)
      if (await isReady(roll)) await roll.click({ timeout: 1000 }).catch(() => undefined)
    }
    expect(readState(game).phase.type).toBe('roll')
  }).toPass({ intervals: [200], timeout: 40_000 })
  let active = readState(game).phase.turn?.active ?? -1

  // The next one wants to be called. The one after that has the sounds as they come.
  const wanting = (active + 1) % 3
  await soundButton(pages[wanting]).click()
  const sheet = pages[wanting].getByRole('dialog', { name: text.title })
  await sheet.getByRole('switch', { name: new RegExp(`^${text.turn}`) }).check()
  await sheet.getByRole('button', { name: t.common.close }).click()

  // Their turns come while nobody looks at their tab.
  const calls = async (seat: number) =>
    (await allHeard(pages[seat])).filter(({ sound }) => sound === 'turn')
  for (let turn = 0; turn < 2; turn++) {
    const next = (active + 1) % 3
    const before = (await calls(next)).length
    await setVisibility(pages[next], 'hidden')
    await expect(async () => {
      // A roll, the robber after a 7, and the end.
      await playStep(pages[active])
      expect((await calls(next)).length).toBe(before + 1)
    }).toPass({ intervals: [100], timeout: 45_000 })
    expect((await calls(next)).at(-1)?.outcome).toBe(next === wanting ? 'played' : 'off')
    await setVisibility(pages[next], 'visible')
    active = next
  }
})

test.describe('on the 3D table', () => {
  test.use({ boardView: 'low' })

  test('the dice knock as they fall, before they can be read, and the robber walks first', async ({
    page,
  }) => {
    test.setTimeout(90_000)
    const asked: string[] = []
    page.on('request', request => asked.push(new URL(request.url()).pathname))
    await page.setViewportSize({ width: 900, height: 640 })
    await page.goto('/dev/movimiento3d?level=low')
    const find = (kind: RegExp) => asked.findIndex(path => kind.test(path))
    await expect.poll(() => find(/effects.*\.mp3$/), { timeout: 30_000 }).toBeGreaterThan(0)
    // The sounds come after what the game needs: the rules and the models.
    expect(find(/\.wasm$/)).toBeGreaterThanOrEqual(0)
    expect(find(/\.wasm$/)).toBeLessThan(find(/effects.*\.mp3$/))
    expect(find(/\.glb$/)).toBeGreaterThanOrEqual(0)
    expect(find(/\.glb$/)).toBeLessThan(find(/effects.*\.mp3$/))
    // The flat board stands in for a table that is slow to be laid, and has sounds of its own. So
    // first the table is laid, and then it is the one on screen.
    await expect(page.getByText(t.board.view.loading)).toHaveCount(0, { timeout: 40_000 })
    const board = page.getByRole('region', { name: t.board.label })
    await expect(board).toHaveAttribute('data-view', 'low', { timeout: 40_000 })
    await page.keyboard.press('Shift')
    await expect
      .poll(async () => (await happen(page, 'road', 600)).at(-1)?.outcome, { timeout: 20_000 })
      .toBe('played')

    // This browser draws slowly, so a sound may come late here, and never early.
    const roll = await happen(page, 'cosecha', 3500)
    const dice = roll.filter(({ sound }) => sound.startsWith('die'))
    expect(dice.length).toBeGreaterThanOrEqual(4)
    expect(new Set(names(dice)).size).toBeGreaterThanOrEqual(2)
    const cards = roll.filter(({ sound }) => sound.startsWith('deal'))
    expect(cards.length).toBeGreaterThan(0)
    // The dice rest after 850 ms, and a card is 950 ms on its way.
    for (const { after } of cards) expect(after).toBeGreaterThan(1650)
    expect(names(roll).indexOf(cards[0].sound)).toBeGreaterThanOrEqual(dice.length)

    // On a long way the thief is already taking the card when the robber stops.
    const [first, ...rest] = names(await happen(page, 'ladron', 3000))
    expect(first).toBe('drag')
    expect(rest.sort()).toEqual(['robber', 'take'])
    await expect(board).toHaveAttribute('data-view', 'low')
  })
})
