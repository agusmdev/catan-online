/**
 * The game screen in every phase and state, on its page for developers, with the examples of the
 * contracts. What the player does there goes to the app's own state machine, and `sent` is what it
 * would send. Real games on the real server are in game.spec.ts.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import { test, expect, gamePage, type Page } from './fixtures'

const contracts = fileURLToPath(new URL('../../contracts/examples', import.meta.url))
const read = (path: string) => JSON.parse(readFileSync(`${contracts}/${path}.json`, 'utf8'))
const got = (name: string, changes: object = {}) => ({
  type: 'message',
  message: { ...read(`socket/ServerMessage/${name}`), ...changes },
})
const text = t.game.screen
const GAME = got('seat_snapshot').message.game_id

const opening = [
  { type: 'token', token: 'one' },
  { type: 'follow', target: { type: 'game', game_id: GAME } },
  { type: 'opened' },
  got('welcome'),
]
/** A game that shows an example view of the engine's contract. */
const showing = (name: string) => {
  const view = read(`engine/View/${name}`)
  // Some examples have three seats, and the snapshot has four people.
  const players = got('seat_snapshot').message.players.slice(0, view.public.players.length)
  return [...opening, got('seat_snapshot', { view, players })]
}

async function open(page: Page, script: object[]) {
  await page.goto('/dev/partida')
  await page.getByLabel(t.connection.dev.script).fill(JSON.stringify(script))
  await page.getByRole('button', { name: t.connection.dev.show }).click()
}

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
/** Words on the screen. The announcer says some of them too, for screen readers only. */
const onScreen = (page: Page, words: string) =>
  page.getByText(words).and(page.locator(':not([data-testid="aloud"] *)'))
const board = (page: Page) => page.getByRole('region', { name: t.board.label })

/** The last move that went out. */
const lastMove = async (page: Page) => {
  const sent = JSON.parse((await page.getByTestId('sent').textContent()) ?? '[]')
  return sent.filter(({ type }: { type: string }) => type === 'move').at(-1)?.move
}

for (const [width, height, least] of [
  [360, 740, 320],
  [768, 1024, 560],
  [1440, 900, 640],
  [844, 390, 390],
  [667, 375, 375],
  [932, 430, 430],
  [1024, 600, 600],
]) {
  test(`the board is the largest thing and every action is in view at ${width}x${height}`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height })
    await open(page, showing('main.owner'))
    await expect(board(page)).toBeVisible()
    expect((await board(page).boundingBox())?.height).toBeGreaterThanOrEqual(least)
    await expect(gamePage(page).end).toBeInViewport({ ratio: 1 })
    await expect(button(page, text.actions.trade)).toBeInViewport({ ratio: 1 })
    if (width < 1280) {
      for (const name of [text.actions.build, text.actions.cards(3)]) {
        await expect(button(page, name)).toBeInViewport({ ratio: 1 })
      }
    }
    await expect(gamePage(page).hand).toBeInViewport({ ratio: 0.95 })
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth
    )
    expect(overflow).toBeLessThanOrEqual(0)
    // Nor does a part of it slide sideways under a finger.
    const sliding = await page.locator('main *').evaluateAll(parts =>
      parts
        .filter(part => part.scrollWidth > part.clientWidth)
        .filter(part => /auto|scroll/.test(getComputedStyle(part).overflowX))
        .map(part => part.className)
    )
    expect(sliding).toEqual([])
  })
}

test('with text at 200% the board keeps its size and the page scrolls', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await open(page, showing('main.owner'))
  await page.evaluate(() => {
    document.documentElement.style.fontSize = '200%'
  })
  await expect(gamePage(page).end).toBeInViewport({ ratio: 1 })
  expect((await board(page).boundingBox())?.height).toBeGreaterThanOrEqual(230)
  const { hand } = gamePage(page)
  await hand.scrollIntoViewIfNeeded()
  await expect(hand).toBeInViewport()
})

/** What a sheet or a dialog shows beyond its own edges, where nobody can read it. */
const cutInDialog = (page: Page) =>
  page
    .getByRole('dialog')
    .last()
    .evaluate(dialog => {
      const { left, right } = dialog.getBoundingClientRect()
      return [...dialog.querySelectorAll('button, img, p, span:not(.sr-only)')]
        .filter(element => {
          const box = element.getBoundingClientRect()
          return box.width > 1 && (box.left < left || box.right > right)
        })
        .map(element => element.textContent || element.tagName)
    })
const enlargeText = (page: Page) =>
  page.evaluate(() => {
    document.documentElement.style.fontSize = '200%'
  })

test('with text at 200% a wide window keeps the board, the hand and the actions', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, showing('main.owner'))
  await enlargeText(page)
  await expect(button(page, text.actions.build)).toBeVisible()
  expect((await board(page).boundingBox())?.width).toBeGreaterThanOrEqual(720)
  await expect(gamePage(page).end).toBeInViewport({ ratio: 1 })
  await expect(gamePage(page).hand).toBeInViewport({ ratio: 0.95 })
})

test('with text at 200% a price on a phone is above its button', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await open(page, showing('main.owner'))
  await enlargeText(page)
  await button(page, text.actions.build).click()
  const sheet = page.getByRole('dialog')
  const road = sheet.getByRole('listitem').first()
  // Both at one moment, because the sheet may still be sliding in.
  const gap = await road.evaluate(item => {
    const cost = [...item.querySelectorAll('img')].at(-1)
    const buy = item.querySelector('button')
    if (!cost || !buy) throw new Error('A road has a price and a button')
    return buy.getBoundingClientRect().top - cost.getBoundingClientRect().bottom
  })
  expect(gap).toBeGreaterThanOrEqual(0)
  await sheet.getByRole('button', { name: t.common.close }).click()
  await expect(sheet).toBeHidden()
})

for (const [view, send] of [
  ['main.owner', t.trade.form.replace],
  ['discard', t.robber.discard.confirm(5)],
] as const) {
  test(`with text at 200% nothing is cut in the sheet of a phone: ${send}`, async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 })
    await open(page, showing(view))
    await enlargeText(page)
    // The discard opens by itself.
    if (view === 'main.owner') await button(page, text.actions.trade).click()
    // The button that sends it can be reached, upright and on its side.
    for (const [width, height] of [
      [360, 740],
      [844, 390],
    ]) {
      await page.setViewportSize({ width, height })
      const action = page.getByRole('dialog').getByRole('button', { name: send, exact: true })
      await action.scrollIntoViewIfNeeded()
      await expect(action).toBeInViewport({ ratio: 1 })
      expect(await cutInDialog(page), `${send} at ${width} px`).toEqual([])
    }
  })
}

test('on a phone on its side a card shows its choice and its button at once', async ({ page }) => {
  await page.setViewportSize({ width: 844, height: 390 })
  const view = read('engine/View/main.owner')
  Object.assign(view.own.development, { year_of_plenty: 1, monopoly: 1 })
  await open(page, [...opening, got('seat_snapshot', { view })])
  await button(page, text.actions.cards(3)).click()
  for (const card of ['year_of_plenty', 'monopoly'] as const) {
    const name = t.hand.development.playNamed(card)
    await button(page, name).click()
    const dialog = page.getByRole('dialog', { name: t.hand.play.title(card) })
    await expect(dialog.getByRole('button', { name })).toBeInViewport({ ratio: 1 })
    await expect(dialog.getByText(t.game.resource.ore, { exact: true })).toBeInViewport({
      ratio: 1,
    })
    await dialog.getByRole('button', { name: t.hand.play.cancel }).click()
  }
})

test.describe('what a phone says', () => {
  test.use({ viewport: { width: 360, height: 740 } })
  const rival = (page: Page, name: string) =>
    page.getByRole('region', { name: text.rivals }).getByRole('region', { name })
  const dialog = (page: Page) => page.getByRole('dialog')

  test('about a rival: a bot is coming, a bot plays, or only a discard is owed', async ({
    page,
  }) => {
    const people = got('seat_snapshot').message.players
    const [grace] = got('game_status.grace').message.players
    people[1] = { ...people[1], connected: false, control: grace.control }
    people[2] = { ...people[2], connected: true, control: { type: 'bot', reason: 'idle' } }
    people[3] = { ...people[3], connected: false }
    const view = read('engine/View/main.owner')
    await open(page, [...opening, got('seat_snapshot', { view, players: people })])
    await expect(rival(page, 'Bruno')).toContainText(/Bot en \d:\d\d/)
    await expect(rival(page, 'Invitado 4821')).toContainText(t.status.player.botPlays)
    await expect(rival(page, 'Ana (blanco)')).toContainText(t.status.player.offline)

    // My turn: Bruno only owes a discard.
    await open(page, showing('discard'))
    await dialog(page).getByRole('button', { name: t.common.close }).click()
    await expect(rival(page, 'Bruno')).toContainText(t.status.player.pending)
    await expect(rival(page, 'Bruno')).not.toContainText(t.status.player.onTurn)
  })

  test('that the connection was lost, also over an open sheet', async ({ page }) => {
    await open(page, [...showing('main.owner'), { type: 'closed' }])
    await button(page, text.actions.trade).click()
    await expect(dialog(page).getByText(t.connection.note.reconnecting)).toBeInViewport()
  })
})

/** The resource cards of the hand that show less than two thirds, or that something lies over. */
const hiddenCards = (page: Page) =>
  gamePage(page)
    .hand.getByRole('listitem')
    .evaluateAll(cards =>
      cards
        .filter(card => {
          const face = card.querySelector('button')
          if (!face) return true
          const { left, top, width, height, bottom } = face.getBoundingClientRect()
          const shown = Math.min(bottom, window.innerHeight) - Math.max(top, 0)
          const over = [0.25, 0.5, 0.9].map(share =>
            document.elementFromPoint(left + width / 2, top + shown * share)
          )
          return shown < (height * 2) / 3 - 1 || !over.every(found => card.contains(found))
        })
        .map(card => card.textContent)
    )

for (const [width, height] of [
  [844, 390],
  [667, 375],
]) {
  test(`the first roll of four on a phone on its side leaves the hand in view at ${width}x${height}`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height })
    const view = read('engine/View/first_player')
    const { server_time } = got('seat_snapshot').message.clocks
    const clock = (seat: number) => ({
      type: 'running',
      seat,
      deadline: server_time + 30_000 - seat * 1000,
      total_ms: 30_000,
    })
    for (const waiting of [
      [0, 1, 2, 3],
      [0, 1, 2],
    ]) {
      view.public.must_act = waiting
      view.public.phase.round = [0, 1, 2, 3].map(seat => ({
        seat,
        dice: waiting.includes(seat) ? null : [2, 3],
      }))
      const clocks = { server_time, seats: waiting.map(clock) }
      await open(page, [...opening, got('seat_snapshot', { view, clocks })])
      // The hand lies on the lower edge, beside the actions: nothing is over it and no card is cut
      // more than the edge of the table cuts it (DESIGN.md: at least two thirds of a card show).
      const actions = page.getByRole('group', { name: text.actions.label })
      await expect(actions).toBeInViewport({ ratio: 1 })
      await expect(gamePage(page).hand).toBeInViewport({ ratio: 0.95 })
      expect(await hiddenCards(page)).toEqual([])
    }
  })
}

test('at the end the points of every plate are the final ones', async ({ page }) => {
  await open(page, [...opening, got('seat_snapshot.finished')])
  await page.getByRole('dialog').getByRole('button', { name: text.over.board }).click()
  const plates = page.getByRole('list', { name: t.status.player.list }).getByRole('listitem')
  await expect(plates.first()).toContainText(t.status.player.points(10))
  await expect(plates.first()).not.toContainText('que solo ves tú')
  await expect(page.getByText(t.hand.development.victory(5, false), { exact: true })).toBeVisible()
  await expect(page.getByText(/Solo tú lo sabes/)).toHaveCount(0)
})

test('rolls the dice, first for the first turn and then for each turn', async ({ page }) => {
  await open(page, showing('first_player'))
  await gamePage(page).roll.click()
  expect(await lastMove(page)).toEqual({ type: 'roll_first' })
  await open(page, showing('roll'))
  await gamePage(page).roll.click()
  expect(await lastMove(page)).toEqual({ type: 'roll_dice' })
  // One move at a time.
  await expect(gamePage(page).roll).toBeDisabled()
})

for (const [where, size] of [
  ['beside the hand', { width: 1440, height: 900 }],
  ['in a sheet', { width: 360, height: 740 }],
] as const) {
  test(`discards exactly what is owed, ${where}`, async ({ page }) => {
    await page.setViewportSize(size)
    await open(page, showing('discard'))
    const confirm = button(page, t.robber.discard.confirm(5))
    const add = (name: string) =>
      page.getByRole('group', { name: t.robber.discard.pick(5) }).getByRole('button', { name })
    for (let left = 2; left > 0; left--) await add('Agregar madera').click()
    for (let left = 2; left > 0; left--) await add('Agregar mineral').click()
    await expect(confirm).toBeDisabled()
    await add('Agregar mineral').click()
    await expect(add('Agregar arcilla')).toBeDisabled()
    await confirm.click()
    const cards = { wood: 2, brick: 0, wool: 0, wheat: 0, ore: 3 }
    expect(await lastMove(page)).toEqual({ type: 'discard', cards })
  })
}

test('buys a card from the sheet of a phone', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await open(page, showing('main.owner'))
  await button(page, text.actions.build).click()
  await button(page, t.hand.buy.actionNamed('development')).click()
  await page
    .getByRole('alertdialog')
    .getByRole('button', { name: t.hand.buy.action.development })
    .click()
  expect(await lastMove(page)).toEqual({ type: 'buy_development' })
})

test('plays a card from the sheet of a phone', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await open(page, showing('main.owner'))
  await button(page, text.actions.cards(3)).click()
  await button(page, t.hand.development.playNamed('knight')).click()
  await page
    .getByRole('dialog', { name: t.hand.play.title('knight') })
    .getByRole('button', { name: t.hand.development.play })
    .click()
  expect(await lastMove(page)).toEqual({ type: 'play_knight' })
})

test('ends the turn', async ({ page }) => {
  await open(page, showing('main.owner'))
  await gamePage(page).end.click()
  expect(await lastMove(page)).toEqual({ type: 'end_turn' })
})

test('says calmly that the connection was lost, and keeps the board', async ({ page }) => {
  await open(page, [...showing('main.owner'), { type: 'closed' }])
  await expect(onScreen(page, t.connection.note.reconnecting)).toBeVisible()
  await expect(board(page)).toBeVisible()
  await expect(gamePage(page).end).toBeDisabled()
  await open(page, [...showing('main.owner'), got('closing.server_restart')])
  await expect(onScreen(page, t.connection.note.restarting)).toBeVisible()
})

test('offers one button where only the player can go on', async ({ page }) => {
  await open(page, [...showing('main.owner'), got('closing.replaced')])
  await expect(page.getByText(t.connection.replaced.title)).toBeVisible()
  await button(page, t.connection.replaced.action).click()
  await expect(board(page)).toBeVisible()
  await open(page, [...opening.slice(0, 3), got('closing.outdated_client')])
  await expect(button(page, t.connection.outdated.action)).toBeVisible()
  await open(page, [...opening, got('error.not_found', { about: 'watch' })])
  await expect(page.getByText(t.connection.gameNotFound.title)).toBeVisible()
})

test('gives the seat back when the person asks', async ({ page }) => {
  await open(page, [...showing('main.owner'), got('game_status.bot_took_over', { seq: 41 })])
  // The other one is what a screen reader says: aloud/Announcer.
  const turn = page.getByRole('region', { name: t.status.turn.label })
  await expect(turn.getByText(t.status.turn.botPlaysForYou)).toBeVisible()
  await button(page, t.status.turn.resume).click()
  await expect(page.getByTestId('sent')).toContainText('resume_play')
})

test('shows the final points with every victory point card', async ({ page }) => {
  await open(page, [...opening, got('seat_snapshot.finished')])
  const results = page.getByRole('dialog', { name: text.over.youWon })
  await expect(results.getByText(text.over.pointCards(5))).toBeVisible()
  await results.getByRole('button', { name: text.over.board }).click()
  await expect(results).toBeHidden()
  await button(page, text.over.results).click()
  await expect(results).toBeVisible()
  await open(page, [...showing('main.owner'), got('game_over.stopped')])
  await expect(page.getByRole('dialog', { name: text.over.stopped })).toBeVisible()
})

test('a spectator sees the table and no hand', async ({ page }) => {
  await open(page, [...opening, got('spectator_snapshot')])
  await expect(page.getByText(t.spectator.table.delay(60))).toBeVisible()
  await expect(gamePage(page).hand).toBeHidden()
})

/** The plates of who is watched, with what each one shows whole. */
const plates = (page: Page) =>
  page
    .getByRole('region', { name: text.players })
    .getByRole('region')
    .evaluateAll(found =>
      found.map(plate => {
        const { x, y, width, height } = plate.getBoundingClientRect()
        const name = [...plate.querySelectorAll('p')].find(
          line => line.textContent === plate.getAttribute('aria-label')
        )
        const points = [...plate.querySelectorAll('p')].find(line => line !== name)
        const inside = (line?: Element) => {
          const box = line?.getBoundingClientRect()
          return !!box && box.width > 0 && box.left >= x && box.right <= x + width
        }
        const isWhole = !!name && name.scrollWidth <= name.clientWidth
        return { x, y, width, height, shown: isWhole && inside(name) && inside(points) }
      })
    )

for (const seats of [3, 4]) {
  for (const [width, height, isLarge] of [
    [360, 740, false],
    [844, 390, false],
    [360, 740, true],
    [844, 390, true],
  ] as const) {
    const size = `${width}x${height}${isLarge ? ' with large text' : ''}`
    test(`who watches ${seats} players sees every name and all points at ${size}`, async ({
      page,
    }) => {
      await page.setViewportSize({ width, height })
      const { public: game } = read(`engine/View/${seats === 3 ? 'setup_road' : 'main.owner'}`)
      const view = { type: 'spectator', public: game }
      const players = got('spectator_snapshot').message.players.slice(0, seats)
      await open(page, [...opening, got('spectator_snapshot', { view, players })])
      if (isLarge) await enlargeText(page)
      await expect(board(page)).toBeVisible()
      await expect
        .poll(async () => (await plates(page)).map(({ shown }) => shown))
        .toEqual(Array(seats).fill(true))
      if (width > height) return
      // Upright the plates fill every row from edge to edge, and are all alike.
      const rows = new Map<number, { x: number; width: number }[]>()
      for (const { x, y, width } of await plates(page)) {
        rows.set(Math.round(y), [...(rows.get(Math.round(y)) ?? []), { x, width }])
      }
      const inRow = isLarge ? Array(seats).fill(1) : seats === 3 ? [3] : [2, 2]
      expect([...rows.values()].map(row => row.length)).toEqual(inRow)
      for (const row of rows.values()) {
        expect(Math.min(...row.map(({ x }) => x))).toBeLessThanOrEqual(8)
        expect(Math.max(...row.map(plate => plate.x + plate.width))).toBeGreaterThanOrEqual(352)
      }
    })
  }
}

test('a game with other rules goes on without hints', async ({ page }) => {
  const view = read('engine/View/roll')
  view.public.rules_version = 0
  await open(page, [...opening, got('seat_snapshot', { view })])
  await expect(page.getByText(text.noRules.text)).toBeVisible()
  await gamePage(page).roll.click()
  expect(await lastMove(page)).toEqual({ type: 'roll_dice' })
})

for (const [view, piece, move] of [
  ['setup_settlement', 'settlement', 'place_settlement'],
  ['setup_road', 'road', 'place_road'],
  ['road_building', 'road', 'place_road'],
  ['move_robber', 'robber', 'move_robber'],
] as const) {
  test(`places on the board after a confirmation: ${view}`, async ({ page }) => {
    await open(page, showing(view))
    const confirm = button(page, t.placing.confirmHere[piece])
    const places = board(page).getByRole('group', { name: /^Lugares/ })
    await places.getByRole('button').first().press('Enter')
    await expect(confirm).toBeEnabled()
    expect(await lastMove(page)).toBeUndefined()
    await confirm.click()
    expect(await lastMove(page)).toMatchObject({ type: move })
  })
}

test.describe('on a phone', () => {
  test.use({ hasTouch: true })

  for (const height of [740, 640]) {
    test(`no place to choose is under a button at 360x${height}`, async ({ page }) => {
      await page.setViewportSize({ width: 360, height })
      for (const view of ['setup_settlement', 'road_building', 'move_robber']) {
        await open(page, showing(view))
        const { places } = gamePage(page)
        await expect(places.first()).toBeVisible()
        const covered = () =>
          places.evaluateAll(found =>
            found
              .filter(place => {
                const { x, y, width, height } = place.getBoundingClientRect()
                const top = document.elementFromPoint(x + width / 2, y + height / 2)
                // Neighbours may overlap: what counts is that the board gets the tap.
                return !top?.closest('[data-target]')
              })
              .map(place => place.getAttribute('aria-label'))
          )
        await expect.poll(covered, view).toEqual([])
      }
    })
  }
})

test('chooses what to build, then where, and may change its mind', async ({ page }) => {
  await open(page, showing('main.owner'))
  await button(page, t.hand.buy.actionNamed('city')).click()
  await expect(gamePage(page).asks(t.placing.ask.city)).toBeVisible()
  await expect(gamePage(page).end).toBeDisabled()
  // The way back stands once, on the board, on every screen.
  await expect(page.getByRole('button', { name: /^Cancelar/ })).toHaveCount(1)
  await button(page, t.placing.cancel).click()
  await expect(gamePage(page).end).toBeEnabled()
  await button(page, t.hand.buy.actionNamed('city')).click()
  await gamePage(page).places.first().press('Enter')
  await gamePage(page).placePiece.click()
  expect(await lastMove(page)).toMatchObject({ type: 'build_city' })
})

test('the hand stays in view while the shop scrolls', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 700 })
  await open(page, showing('main.owner'))
  const shop = page.getByRole('region', { name: t.hand.buy.title })
  const last = shop.getByRole('button', { name: t.hand.buy.actionNamed('development') })
  await expect(last).not.toBeInViewport({ ratio: 1 })
  await last.scrollIntoViewIfNeeded()
  await expect(last).toBeInViewport({ ratio: 1 })
  await expect(gamePage(page).hand).toBeInViewport({ ratio: 0.95 })
  expect(await hiddenCards(page)).toEqual([])
  // The lower edge of the table hides a third of a card at most, and it rises whole when touched.
  const play = button(page, t.hand.development.playNamed('knight'))
  await expect(play).toBeInViewport({ ratio: 0.66 })
  const before = await gamePage(page).hand.boundingBox()
  await play.hover()
  await expect(play.locator('img').last()).toBeInViewport({ ratio: 0.99 })
  // What the card does lies over the table, and moves nothing in the hand.
  const effect = page
    .getByText(t.hand.development.effect.knight, { exact: true })
    .and(page.locator('p'))
  await expect(effect).toBeInViewport({ ratio: 1 })
  expect(await gamePage(page).hand.boundingBox()).toEqual(before)
  // It leaves the raised card whole.
  const raised = await play.locator('img').last().boundingBox()
  const words = await effect.boundingBox()
  expect((words?.y ?? 0) + (words?.height ?? 0)).toBeLessThan(raised?.y ?? 0)
})

test('the log says that a bot played only where it played for a person', async ({ page }) => {
  const snapshot = got('seat_snapshot').message
  const players = snapshot.players.map((player: { seat: number }) =>
    player.seat === 1 ? { type: 'bot', seat: 1, level: 'easy', connected: true } : player
  )
  const road = (seat: number) => ({ type: 'road_built', seat, edge: 0, source: 'purchase' })
  const recent = [
    { seq: 38, origin: 'bot', events: [road(1)] },
    { seq: 39, origin: 'bot', events: [{ type: 'turn_started', seat: 2, number: 8 }] },
    { seq: 40, origin: 'bot', events: [road(2)] },
    { seq: 41, origin: 'bot', events: [{ type: 'turn_started', seat: 0, number: 9 }] },
  ]
  await page.setViewportSize({ width: 1440, height: 900 })
  await open(page, [...opening, got('seat_snapshot', { players, recent })])
  // The log is a scroll with its last line on it: open it.
  await page.getByRole('button', { name: new RegExp(`^${text.log}`) }).click()
  const lines = page.getByRole('region', { name: t.status.log.title }).getByRole('listitem')
  await expect(lines).toHaveCount(4)
  await expect(lines.filter({ hasText: t.status.log.byBot })).toHaveCount(1)
  await expect(lines.nth(2)).toContainText(t.status.log.byBot)
})
