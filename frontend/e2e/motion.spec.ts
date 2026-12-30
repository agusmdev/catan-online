/**
 * What moves on the table when something happens in the game: three browsers, the real server and
 * its engine. A scene lasts under a second, so no check looks for one while it plays: the page
 * itself writes down every step and every scene, and the checks read that later.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import {
  expect,
  gamePage,
  isReady,
  registerUser,
  startGame,
  test,
  type APIRequestContext,
  type Page,
  type TestUser,
} from './fixtures'
import { film, filmed, motion, scenes, type Scene } from './support/film'
import { deal, draw, giveCards, readState, RESOURCES, type State } from './support/game-state'

const { corners } = JSON.parse(
  readFileSync(fileURLToPath(new URL('../../contracts/board.json', import.meta.url)), 'utf8')
) as { corners: { corner: number; hexes: number[] }[] }

const lastStep = (page: Page) => motion(page).getAttribute('data-step')
const seqOf = (step: string | null | undefined) => Number(step?.split(' ')[1])
const boardBox = (page: Page) =>
  page
    .locator('[data-table=board]')
    .evaluate(board => JSON.stringify(board.getBoundingClientRect()))

/** Waits until every page shows the same newest move. */
async function together(pages: Page[]) {
  await expect(async () => {
    const seqs = await Promise.all(pages.map(async page => seqOf(await lastStep(page))))
    expect(new Set(seqs).size).toBe(1)
  }).toPass({ intervals: [100] })
}

/** A beginners' board, which needs no setup, on a phone, a tablet and a wide screen. */
async function sitDown(api: APIRequestContext, loginAs: (user: TestUser) => Promise<Page>) {
  const users = [await registerUser(api), await registerUser(api), await registerUser(api)]
  const game = await startGame(api, users)
  const sizes = [
    { width: 360, height: 740 },
    { width: 768, height: 1024 },
    { width: 1440, height: 900 },
  ]
  const pages = await Promise.all(users.map(loginAs))
  await Promise.all(
    pages.map(async (page, seat) => {
      await page.setViewportSize(sizes[seat])
      await page.goto(`/partida/${game}`)
      await expect(gamePage(page).board).toBeVisible()
    })
  )
  return { game, pages }
}

const reloadAll = (pages: Page[]) =>
  Promise.all(
    pages.map(async page => {
      await page.reload()
      await expect(gamePage(page).board).toBeVisible()
    })
  )

/** Rolls for the first turn, again after a tie. Returns the seat that begins. */
async function chooseFirst(game: string, pages: Page[]): Promise<number> {
  await expect(async () => {
    if (readState(game).phase.type !== 'first_player') return
    for (const page of pages) {
      const { roll } = gamePage(page)
      if (await isReady(roll)) await roll.click({ timeout: 1000 }).catch(() => undefined)
    }
    expect(readState(game).phase.type).toBe('roll')
  }).toPass({ intervals: [200], timeout: 40_000 })
  await together(pages)
  return readState(game).phase.turn?.active ?? -1
}

/** A hex that touches buildings of this seat and of nobody else. */
function hexOnlyOf({ board, buildings, robber }: State, seat: number): number {
  const owners = board.hexes.map((_, hex) =>
    corners
      .filter(({ hexes }) => hexes.includes(hex))
      .flatMap(({ corner }) => buildings[corner]?.seat ?? [])
  )
  return owners.findIndex(
    (seats, hex) => hex !== robber && seats.length > 0 && seats.every(owner => owner === seat)
  )
}

/** `seat resource` for each card that somebody has now and had not before. */
const gained = (before: State, after: State) =>
  after.players.flatMap(({ resources }, seat) =>
    RESOURCES.flatMap(resource =>
      Array.from(
        { length: Math.max(0, resources[resource] - before.players[seat].resources[resource]) },
        () => `${seat} ${resource}`
      )
    )
  )
const landed = (cards: Scene[]) =>
  cards.map(({ data }) => `${data.to?.replace('seat-', '')} ${data.cardShown}`).sort()

test('steps come once and in order; dice and cards show what the server rolled', async ({
  api,
  loginAs,
}) => {
  test.setTimeout(120_000)
  const { game, pages } = await sitDown(api, loginAs)
  // The first load is a jump and animates nothing.
  for (const page of pages) expect(await lastStep(page)).toMatch(/^jump \d+ false$/)
  await Promise.all(pages.map(film))
  const from = await Promise.all(pages.map(async page => seqOf(await lastStep(page))))

  const first = await chooseFirst(game, pages)
  const start = readState(game)
  for (const [seat, page] of pages.entries()) {
    const { steps, scenes } = await filmed(page)
    // A roll of somebody else may have come before the page began to write.
    const seqs = steps.filter(step => seqOf(step) > from[seat])
    expect(seqs).toEqual(seqs.map((_, index) => `move ${from[seat] + index + 1} true`))
    expect(seqs.length).toBeGreaterThan(0)
    expect(scenes.some(({ data }) => data.motion === 'dice')).toBe(true)
    // The first cards come from hexes, to everyone.
    const cards = scenes.filter(({ data }) => data.motion === 'card')
    const none = structuredClone(start)
    for (const player of none.players)
      for (const resource of RESOURCES) player.resources[resource] = 0
    expect(landed(cards)).toEqual(gained(none, start).sort())
  }

  // Turns go on until a roll gives something. After a 7 nobody holds enough to discard.
  const page = pages[first]
  let before = start
  let after = start
  await expect(async () => {
    before = readState(game)
    if (before.phase.type !== 'roll') {
      deal(game, state => {
        state.phase = { type: 'roll', turn: state.phase.turn }
      })
      before = readState(game)
      await reloadAll(pages)
    }
    await Promise.all(pages.map(film))
    await gamePage(page).roll.click()
    await expect.poll(() => readState(game).phase.type).not.toBe('roll')
    after = readState(game)
    expect(gained(before, after)).not.toEqual([])
  }).toPass({ intervals: [100], timeout: 60_000 })
  await together(pages)

  const dice = after.phase.dice ?? []
  const sum = dice[0] + dice[1]
  for (const viewer of pages) {
    const thrown = await scenes(viewer, 'dice')
    expect(thrown.map(({ data }) => data.values)).toEqual([dice.join()])
    await expect(
      viewer.getByRole('img', { name: t.design.parts.dice(dice[0], dice[1]) })
    ).toBeVisible()
    const cards = await scenes(viewer, 'card')
    expect(landed(cards)).toEqual(gained(before, after).sort())
    for (const { data } of cards) {
      const hex = Number(data.from?.replace('hex-', ''))
      expect(after.board.hexes[hex].number).toBe(sum)
    }
    for (const scene of (await filmed(viewer)).scenes) {
      expect(scene.changes).toEqual(['opacity', 'transform'])
      expect(scene.moves).toBe(true)
    }
    // Everything ends by itself, and nothing in it ever takes a tap or moved the board.
    await expect(motion(viewer).locator('[data-motion]')).toHaveCount(0)
    const box = await boardBox(viewer)
    expect((await filmed(viewer)).scenes.map(({ board }) => board)).toEqual(
      (await filmed(viewer)).scenes.map(() => box)
    )
    await expect(motion(viewer)).toHaveCSS('pointer-events', 'none')
  }

  // One browser loses its connection, and the game goes on without it.
  const away = pages[(first + 2) % 3]
  await film(away)
  await away.context().setOffline(true)

  // Playwright's tabs are always visible, so the test says what a hidden one would.
  const hidden = pages[(first + 1) % 3]
  const setVisibility = (state: DocumentVisibilityState) =>
    hidden.evaluate(value => {
      Object.defineProperty(document, 'visibilityState', { value, configurable: true })
      document.dispatchEvent(new Event('visibilitychange'))
    }, state)
  await setVisibility('hidden')
  await film(hidden)
  await gamePage(page).end.click()
  await gamePage(hidden).roll.click()
  await expect.poll(async () => (await filmed(hidden)).steps.length).toBeGreaterThanOrEqual(2)
  const unseen = await filmed(hidden)
  expect(unseen.steps.every(step => /^move \d+ false$/.test(step))).toBe(true)
  expect(unseen.scenes).toEqual([])
  await setVisibility('visible')

  // When it comes back it jumps to the state of now.
  await expect(gamePage(away).lost).toBeVisible({ timeout: 25_000 })
  await away.context().setOffline(false)
  await expect(gamePage(away).lost).toBeHidden({ timeout: 20_000 })
  await together(pages)
  const back = await filmed(away)
  expect(back.steps.length).toBeGreaterThan(0)
  expect(back.steps.every(step => /^jump \d+ false$/.test(step))).toBe(true)
  expect(back.scenes).toEqual([])
})

test('a stolen card stays secret, awards move, and the winner is celebrated', async ({
  api,
  loginAs,
}) => {
  test.setTimeout(120_000)
  const { game, pages } = await sitDown(api, loginAs)
  const seat = await chooseFirst(game, pages)
  const holder = (seat + 1) % 3
  const third = (seat + 2) % 3
  // The next Knight takes the army from its owner, and the next city wins the game.
  deal(game, state => {
    const { turn } = state.phase
    state.phase = { type: 'main', turn, dice: [2, 3], trade: { offer: null, proposals: [] } }
    draw(state, 'knight', 7)
    draw(state, 'victory_point', 5)
    state.players[seat].played.knight = 3
    state.players[seat].development.knight = 1
    state.players[seat].development.victory_point = 5
    state.players[holder].played.knight = 3
    state.largest_army = holder
    for (const other of [seat, holder, third]) giveCards(state, other, other === seat ? 3 : 1)
  })
  // The third player wants less motion.
  await pages[third].emulateMedia({ reducedMotion: 'reduce' })
  await reloadAll(pages)
  await Promise.all(pages.map(film))
  const page = pages[seat]
  const button = (name: string) => page.getByRole('button', { name, exact: true })

  // From 1280 px cards are always there, and the shop opens by itself: then its button closes it.
  // On a smaller screen they are in a sheet.
  const open = (name: string, wanted: string) =>
    expect(async () => {
      if (!(await button(wanted).isVisible())) await button(name).click({ timeout: 1000 })
      await expect(button(wanted)).toBeVisible({ timeout: 1000 })
    }).toPass({ intervals: [100] })
  const place = async () => {
    await gamePage(page).places.first().press('Enter')
    await gamePage(page).placePiece.click()
  }

  const play = t.hand.development.playNamed('knight')
  await open(t.game.screen.actions.cards(6), play)
  await button(play).click()
  await page
    .getByRole('dialog', { name: t.hand.play.title('knight') })
    .getByRole('button', { name: t.hand.development.play })
    .click()
  for (const viewer of pages) {
    await expect.poll(async () => (await scenes(viewer, 'award')).length).toBe(1)
    const [award] = await scenes(viewer, 'award')
    expect(award.data).toMatchObject({
      award: 'largest_army',
      from: `seat-${holder}`,
      to: `seat-${seat}`,
    })
    expect(award.changes).toEqual(['opacity', 'transform'])
    expect(award.moves).toBe(viewer !== pages[third])
  }

  // The robber goes to a hex that only the third player touches, so the victim is known.
  const hands = readState(game)
  await page.locator(`[data-target="hex-${hexOnlyOf(hands, third)}"]`).press('Enter')
  await gamePage(page).placePiece.click()
  await expect(async () => {
    const steal = gamePage(page).steal.first()
    if (await isReady(steal)) await steal.click({ timeout: 1000 })
    expect(['move_robber', 'steal']).not.toContain(readState(game).phase.type)
  }).toPass({ intervals: [100] })
  await together(pages)
  const [taken] = gained(hands, readState(game)).map(card => card.split(' ')[1])
  const theft = { motion: 'card', from: `seat-${third}`, to: `seat-${seat}` }
  const cardsOf = async (viewer: Page) => (await scenes(viewer, 'card')).map(({ data }) => data)
  expect(await cardsOf(page)).toEqual([{ ...theft, cardShown: taken }])
  expect(await cardsOf(pages[holder])).toEqual([{ ...theft, cardShown: 'back' }])
  expect(await cardsOf(pages[third])).toEqual([])

  // One player taps as soon as the victory shows. The page does it: a tap from here may come late
  // on a slow machine, and would close the results.
  await motion(pages[holder]).evaluate(layer => {
    new MutationObserver((_, observer) => {
      if (!layer.querySelector('[data-motion=victory]')) return
      observer.disconnect()
      document.body.click()
      requestAnimationFrame(() => {
        Object.assign(window, { leftAfterTap: layer.querySelectorAll('[data-motion]').length })
      })
    }).observe(layer, { childList: true })
  })

  // The own city already stands there, and comes down for the others.
  const buyCity = t.hand.buy.actionNamed('city')
  await open(t.game.screen.actions.build, buyCity)
  await button(buyCity).click()
  await place()
  for (const viewer of pages) {
    await expect.poll(async () => (await scenes(viewer, 'victory')).length).toBe(1)
    const [piece] = await scenes(viewer, 'piece')
    expect(piece.data.own).toBe(String(viewer === page))
    const fades = viewer !== page
    expect(piece.changes.includes('opacity')).toBe(fades)
    expect(piece.moves).toBe(viewer !== pages[third])
    const [victory] = await scenes(viewer, 'victory')
    expect(victory.data.winner).toBe(String(seat))
    expect(victory.hasDialog).toBe(false)
    expect(victory.moves).toBe(viewer !== pages[third])
  }
  // The tap ended it at once. The results open after it, and by themselves for the others.
  await expect
    .poll(() => pages[holder].evaluate(() => (window as { leftAfterTap?: number }).leftAfterTap))
    .toBe(0)
  for (const viewer of pages) {
    const title =
      viewer === page ? t.game.screen.over.youWon : new RegExp(t.game.screen.over.won('').trim())
    await expect(viewer.getByRole('dialog', { name: title })).toBeVisible()
  }
})

test('the page for developers plays every movement with a view that the rules accept', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/dev/movimiento3d?level=flat')
  const buy = page.getByRole('button', { name: t.hand.buy.actionNamed('development'), exact: true })
  await expect(buy).toBeEnabled()
  // One after the other, with time for the engine's answer to each. A view that it refuses stays
  // refused, because the next movement starts from it, and then the screen says so.
  const refused = await page.evaluate(
    async ([names, words]) => {
      const { play } = window as unknown as { play: (name: string) => void }
      const answers = () => new Promise(done => setTimeout(() => requestAnimationFrame(done), 150))
      for (const name of names) {
        play(name)
        await answers()
        if (document.body.textContent?.includes(words)) return name
      }
      return null
    },
    [Object.keys(t.dev.motion3d.scenes), t.game.screen.noRules.text] as const
  )
  expect(refused).toBeNull()
  await expect(buy).toBeEnabled()
  await expect(page.getByText(t.game.screen.noRules.text)).toHaveCount(0)
})
